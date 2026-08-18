import datetime
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Optional

from send2trash import send2trash

from app_launcher import detect_app_command, launch_app
from audio import PushToTalkRecorder
from config import (
    ASSISTANT_NAME,
    GOODBYE_RESPONSE,
    GREETING_RESPONSE,
    IDENTITY_RESPONSE,
    UNKNOWN_RESPONSE,
)
from memory import (
    add_fact,
    add_preference,
    get_memory_summary,
    load_memory,
    set_user_name,
)
from online_ai import ask_online_ai
from stt import NixSpeechRecognition
from system_info import (
    get_cpu_status,
    get_disk_status,
    get_full_system_status,
    get_ram_status,
    get_uptime_status,
)
from tts import NixVoice


HOME = Path.home()

ALLOWED_FOLDERS = {
    "desktop": HOME / "Desktop",
    "documents": HOME / "Documents",
    "downloads": HOME / "Downloads",
    "pictures": HOME / "Pictures",
    "music": HOME / "Music",
    "videos": HOME / "Videos",
}

FOLDER_ALIASES = {
    "desktop": "desktop",
    "document": "documents",
    "documents": "documents",
    "download": "downloads",
    "downloads": "downloads",
    "picture": "pictures",
    "pictures": "pictures",
    "photo": "pictures",
    "photos": "pictures",
    "music": "music",
    "video": "videos",
    "videos": "videos",
}

EXIT_MESSAGES = {
    "exit",
    "quit",
    "bye",
    "bye nix",
    "goodbye",
    "good bye",
    "goodbye nix",
    "good bye nix",
    "see you",
    "see you later",
    "talk to you later",
    "catch you later",
    "stop nix",
    "close nix",
    "shut down nix",
}

GREETINGS = {
    "hi nix",
    "hello nix",
    "hey nix",
    "hi",
    "hello",
    "hey",
}

IDENTITY_QUESTIONS = {
    "who are you",
    "who are you nix",
    "nix who are you",
    "what are you",
    "what is nix",
}

RAM_WORDS = {"ram", "memory"}
CPU_WORDS = {"cpu", "processor", "processing"}
DISK_WORDS = {"disk", "storage", "space", "drive", "hard drive", "harddisk"}
UPTIME_PHRASES = {"uptime", "running", "booted", "started", "on for"}

GENERAL_STATUS_PHRASES = {
    "system status",
    "system health",
    "computer health",
    "computer status",
    "performance report",
    "resource usage",
    "how is my computer",
    "how is my pc",
    "check my system",
    "how is my system",
}

AVAILABLE_RAM_PHRASES = {
    "free memory",
    "free ram",
    "available memory",
    "available ram",
    "memory left",
    "ram left",
    "memory free",
    "ram free",
}

MEMORY_QUERY_PHRASES = {
    "what do you remember",
    "what do you know about me",
    "what do you know about my",
    "tell me what you remember",
}


def normalise_message(message: str) -> str:
    translation = str.maketrans({char: " " for char in "?!.,'"})
    return " ".join(message.lower().translate(translation).split())


def clean_for_speech(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = re.sub(r"`([^`]*)`", r"\1", text)
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"[_~]", "", text)
    text = re.sub(r"[•▪◦]", "", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_after_phrase(text: str, phrase: str) -> Optional[str]:
    marker = f"{phrase} "
    if not text.startswith(marker):
        return None

    value = text[len(marker):].strip()
    if not value:
        return None

    for separator in (" and ", " or ", " also ", " but ", " so "):
        if separator in value:
            value = value.split(separator, 1)[0].strip()

    return value or None


def get_allowed_location(text: str) -> tuple[str, Path]:
    lowered = normalise_message(text)

    for alias, folder_key in FOLDER_ALIASES.items():
        if re.search(rf"\b{re.escape(alias)}\b", lowered):
            folder = ALLOWED_FOLDERS[folder_key]
            folder.mkdir(parents=True, exist_ok=True)
            return folder_key, folder

    folder = ALLOWED_FOLDERS["documents"]
    folder.mkdir(parents=True, exist_ok=True)
    return "documents", folder


def safe_file_name(name: str) -> str:
    name = name.strip().strip("\"' ")
    name = re.sub(r"\s+", " ", name)

    if not name or name in {".", ".."}:
        raise ValueError("Please say a valid file or folder name.")

    if "/" in name or "\\" in name or "\x00" in name:
        raise ValueError("Names cannot contain slashes.")

    return name


def open_path(path: Path) -> bool:
    try:
        subprocess.Popen(
            ["xdg-open", str(path)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True
    except OSError:
        return False


def create_folder(name: str, request_text: str) -> str:
    try:
        name = safe_file_name(name)
    except ValueError as error:
        return str(error)

    location_name, location = get_allowed_location(request_text)
    target = location / name

    if target.exists():
        return f"{name} already exists in {location_name}."

    try:
        target.mkdir()
    except OSError as error:
        return f"I could not create {name} in {location_name}: {error}."

    open_path(target)
    return f"Created the folder {name} in {location_name}."


def create_text_file(name: str, request_text: str) -> str:
    try:
        name = safe_file_name(name)
    except ValueError as error:
        return str(error)

    if "." not in Path(name).name:
        name = f"{name}.txt"

    location_name, location = get_allowed_location(request_text)
    target = location / name

    if target.exists():
        return f"{name} already exists in {location_name}."

    try:
        target.touch(exist_ok=False)
    except OSError as error:
        return f"I could not create {name} in {location_name}: {error}."

    open_path(target)
    return f"Created the file {name} in {location_name}."


def open_allowed_location(request_text: str) -> str:
    location_name, location = get_allowed_location(request_text)

    if open_path(location):
        return f"Opening {location_name}."

    return f"I could not open {location_name}."


def search_allowed_files(query: str, limit: int = 10) -> list[Path]:
    cleaned_query = normalise_message(query)
    if not cleaned_query:
        return []

    results: list[Path] = []
    seen: set[Path] = set()

    for base_folder in ALLOWED_FOLDERS.values():
        if not base_folder.exists():
            continue

        try:
            for path in base_folder.rglob("*"):
                if cleaned_query in normalise_message(path.name):
                    resolved_path = path.resolve()
                    if resolved_path not in seen:
                        seen.add(resolved_path)
                        results.append(path)

                    if len(results) >= limit:
                        return results
        except (OSError, PermissionError):
            continue

    return results


def readable_path(path: Path) -> str:
    try:
        return str(path.relative_to(HOME))
    except ValueError:
        return str(path)


def find_and_open(query: str) -> str:
    results = search_allowed_files(query)

    if not results:
        return f"I could not find a file or folder matching {query}."

    if len(results) == 1:
        result = results[0]
        if open_path(result):
            item_type = "folder" if result.is_dir() else "file"
            return f"I found and opened the {item_type} {result.name}."
        return f"I found {result.name}, but could not open it."

    shown = "; ".join(readable_path(path) for path in results[:5])
    extra = "" if len(results) <= 5 else f" There are {len(results) - 5} more matches."
    return f"I found {len(results)} matches: {shown}.{extra} Please be more specific."


def find_and_trash(query: str) -> str:
    results = search_allowed_files(query)

    if not results:
        return f"I could not find a file or folder matching {query}."

    if len(results) > 1:
        shown = "; ".join(readable_path(path) for path in results[:5])
        extra = "" if len(results) <= 5 else f" There are {len(results) - 5} more matches."
        return f"I found {len(results)} matches: {shown}.{extra} Please be more specific."

    target = results[0]
    item_type = "folder" if target.is_dir() else "file"

    try:
        send2trash(str(target))
    except (PermissionError, OSError) as error:
        return f"I could not move {target.name} to Trash: {error}."

    return f"Moved the {item_type} {target.name} to Trash."


def get_file_manager_response(user_message: str) -> Optional[str]:
    message = normalise_message(user_message)

    folder_match = re.match(
        r"^(?:create|make|get|add|new)\s+(?:a\s+)?(?:new\s+)?"
        r"(?:folder|directory)(?:\s+(?:called|named))?\s+(.+)$",
        message,
    )
    if folder_match:
        raw_name = folder_match.group(1).strip()
        name = re.split(r"\s+(?:in|inside|on)\s+", raw_name, maxsplit=1)[0]
        return create_folder(name, message)

    file_match = re.match(
        r"^(?:create|make|get|add|new)\s+(?:a\s+)?(?:new\s+)?"
        r"(?:(?:text\s+)?file)(?:\s+(?:called|named))?\s+(.+)$",
        message,
    )
    if file_match:
        raw_name = file_match.group(1).strip()
        name = re.split(r"\s+(?:in|inside|on)\s+", raw_name, maxsplit=1)[0]
        return create_text_file(name, message)

    delete_match = re.match(
        r"^(?:delete|remove|trash)\s+(?:the\s+)?"
        r"(?:(?:file|folder|directory)\s+)?(.+)$",
        message,
    )
    if delete_match:
        return find_and_trash(delete_match.group(1).strip())

    if re.match(
        r"^(?:open|show)\s+(?:my\s+)?"
        r"(?:desktop|documents?|downloads?|pictures?|photos?|music|videos?)$",
        message,
    ):
        return open_allowed_location(message)

    search_match = re.match(
        r"^(?:find|search(?:\s+for)?)\s+(?:my\s+)?"
        r"(?:(?:file|folder|directory)\s+)?(.+)$",
        message,
    )
    if search_match:
        return find_and_open(search_match.group(1).strip())

    return None


def get_memory_response(message: str, memory: dict) -> Optional[str]:
    name = extract_after_phrase(message, "my name is")
    if name:
        set_user_name(memory, name)
        return f"Got it. I'll remember your name is {memory['user_name']}."

    preference = extract_after_phrase(message, "i prefer")
    if preference is None:
        preference = extract_after_phrase(message, "i like")
    if preference:
        add_preference(memory, preference)
        return f"Understood. I'll remember you prefer {preference}."

    fact = extract_after_phrase(message, "remember that")
    if fact is None:
        fact = extract_after_phrase(message, "note that")
    if fact:
        add_fact(memory, fact)
        return "I've saved that to my memory."

    if any(phrase in message for phrase in MEMORY_QUERY_PHRASES):
        return f"Here is what I remember: {get_memory_summary(memory)}"

    return None


def get_system_response(message: str) -> Optional[str]:
    if any(phrase in message for phrase in GENERAL_STATUS_PHRASES):
        return get_full_system_status()

    responses = []

    if any(word in message for word in RAM_WORDS):
        include_available = any(
            phrase in message for phrase in AVAILABLE_RAM_PHRASES
        )
        responses.append(get_ram_status(include_available=include_available))

    if any(word in message for word in CPU_WORDS):
        responses.append(get_cpu_status())

    if any(word in message for word in DISK_WORDS):
        responses.append(get_disk_status())

    if any(phrase in message for phrase in UPTIME_PHRASES):
        responses.append(get_uptime_status())

    return " ".join(responses) if responses else None


def get_nix_response(user_message: str, memory: dict) -> str:
    message = normalise_message(user_message)

    if message in EXIT_MESSAGES:
        return GOODBYE_RESPONSE

    file_manager_response = get_file_manager_response(user_message)
    if file_manager_response is not None:
        return file_manager_response

    app_key = detect_app_command(message)
    if app_key is not None:
        _, response = launch_app(app_key)
        return response

    memory_response = get_memory_response(message, memory)
    if memory_response is not None:
        return memory_response

    if message in GREETINGS:
        user_name = memory.get("user_name")
        if user_name:
            return f"{GREETING_RESPONSE}, {user_name}."
        return GREETING_RESPONSE

    if message in IDENTITY_QUESTIONS:
        return IDENTITY_RESPONSE

    system_response = get_system_response(message)
    if system_response is not None:
        return system_response

    if "time" in message:
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"The time is {current_time}."

    if "date" in message:
        current_date = datetime.datetime.now().strftime("%A, %d %B %Y")
        return f"Today is {current_date}."

    online_response = ask_online_ai(user_message)
    if online_response is not None:
        return online_response

    return UNKNOWN_RESPONSE


def play_startup_sequence(voice: NixVoice) -> None:
    print("\a", end="", flush=True)
    voice.speak("System initialising.")
    time.sleep(1)
    voice.speak("Systems perfect.")
    time.sleep(1)
    voice.speak("System is ready.")


def main() -> None:
    print("=" * 64)
    print(f"{ASSISTANT_NAME} v1.0 — Offline + Online Hybrid Assistant")
    print("Input: Hold RIGHT ALT while speaking, then release it.")
    print("Say 'bye' or 'goodbye' to close NIX.")
    print("=" * 64)

    voice = NixVoice()
    speech_recognition = NixSpeechRecognition()
    recorder = PushToTalkRecorder()
    memory = load_memory()

    print("NIX: Starting system sequence...", flush=True)
    play_startup_sequence(voice)
    print("NIX: System ready.", flush=True)

    try:
        while True:
            audio = recorder.record_next_command()
            user_message = speech_recognition.transcribe(audio)

            if not user_message:
                print("NIX: I did not hear anything clearly. Please try again.")
                continue

            print(f"You: {user_message}")
            response = get_nix_response(user_message, memory)
            print(f"{ASSISTANT_NAME}: {response}", flush=True)

            speech_thread = threading.Thread(
                target=voice.speak,
                args=(clean_for_speech(response),),
                daemon=True,
            )
            speech_thread.start()
            speech_thread.join()

            if normalise_message(user_message) in EXIT_MESSAGES:
                break

    except KeyboardInterrupt:
        print("\nNIX: Stopped from the keyboard.")
    finally:
        recorder.close()


if __name__ == "__main__":
    main()
import datetime
import re
import threading
from typing import Optional

from app_launcher import detect_app_command, launch_app
from audio import PushToTalkRecorder
from config import (
    ASSISTANT_NAME,
    GOODBYE_RESPONSE,
    GREETING_RESPONSE,
    IDENTITY_RESPONSE,
    UNKNOWN_RESPONSE,
)
from file_manager import (
    create_folder,
    create_text_file,
    find_and_open,
    find_and_trash,
    open_location,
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


EXIT_MESSAGES = {
    "exit", "quit", "bye", "bye nix", "goodbye", "good bye",
    "goodbye nix", "good bye nix", "see you", "see you later",
    "talk to you later", "catch you later", "stop nix", "close nix",
    "shut down nix",
}

GREETINGS = {"hi nix", "hello nix", "hey nix", "hi", "hello", "hey"}

IDENTITY_QUESTIONS = {
    "who are you", "who are you nix", "nix who are you",
    "what are you", "what is nix",
}

RAM_WORDS = {"ram", "memory"}
CPU_WORDS = {"cpu", "processor", "processing"}
DISK_WORDS = {"disk", "storage", "space", "drive", "hard drive", "harddisk"}
UPTIME_PHRASES = {"uptime", "running", "booted", "started", "on for"}

GENERAL_STATUS_PHRASES = {
    "system status", "system health", "computer health", "computer status",
    "performance report", "resource usage", "how is my computer",
    "how is my pc", "check my system", "how is my system",
}

AVAILABLE_RAM_PHRASES = {
    "free memory", "free ram", "available memory", "available ram",
    "memory left", "ram left", "memory free", "ram free",
}

MEMORY_QUERY_PHRASES = {
    "what do you remember", "what do you know about me",
    "what do you know about my", "tell me what you remember",
}


FOLDER_WORDS = r"(?:folder|directory)"
FILE_WORDS = r"(?:file|text file)"
LOCATION_WORDS = r"(?:in|inside|on)"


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
    text = re.sub(r"\s+", " ", text)
    return text.strip()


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


def get_file_manager_response(user_message: str) -> Optional[str]:
    message = normalise_message(user_message)

    folder_match = re.match(
        rf"^(?:create|make|get|add|new)\s+(?:a\s+)?(?:new\s+)?"
        rf"{FOLDER_WORDS}(?:\s+(?:called|named))?\s+(.+)$",
        message,
    )
    if folder_match:
        raw = folder_match.group(1).strip()
        parts = re.split(rf"\s+{LOCATION_WORDS}\s+", raw, maxsplit=1)
        return create_folder(parts[0].strip(), message)

    file_match = re.match(
        rf"^(?:create|make|get|add|new)\s+(?:a\s+)?(?:new\s+)?"
        rf"{FILE_WORDS}(?:\s+(?:called|named))?\s+(.+)$",
        message,
    )
    if file_match:
        raw = file_match.group(1).strip()
        parts = re.split(rf"\s+{LOCATION_WORDS}\s+", raw, maxsplit=1)
        return create_text_file(parts[0].strip(), message)

    delete_match = re.match(
        rf"^(?:delete|remove|trash)\s+(?:the\s+)?"
        rf"(?:(?:file|folder|directory)\s+)?(.+)$",
        message,
    )
    if delete_match:
        return find_and_trash(delete_match.group(1).strip())

    if re.match(
        r"^(?:open|show)\s+(?:my\s+)?"
        r"(?:desktop|documents?|downloads?|pictures?|photos?|music|videos?)$",
        message,
    ):
        return open_location(message)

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

    file_response = get_file_manager_response(user_message)
    if file_response is not None:
        return file_response

    app_key = detect_app_command(message)
    if app_key is not None:
        _, response = launch_app(app_key)
        return response

    memory_response = get_memory_response(message, memory)
    if memory_response is not None:
        return memory_response

    if message in GREETINGS:
        user_name = memory.get("user_name")
        return f"{GREETING_RESPONSE}, {user_name}." if user_name else GREETING_RESPONSE

    if message in IDENTITY_QUESTIONS:
        return IDENTITY_RESPONSE

    system_response = get_system_response(message)
    if system_response is not None:
        return system_response

    if "time" in message:
        return f"The time is {datetime.datetime.now().strftime('%I:%M %p')}."

    if "date" in message:
        return f"Today is {datetime.datetime.now().strftime('%A, %d %B %Y')}."

    online_response = ask_online_ai(user_message)
    return online_response if online_response is not None else UNKNOWN_RESPONSE


def main() -> None:
    print("=" * 64)
    print(f"{ASSISTANT_NAME} v0.9 — Offline + Online Hybrid Assistant")
    print("Input: Hold RIGHT ALT while speaking, then release it.")
    print("Say 'bye' or 'goodbye' to close NIX.")
    print("=" * 64)

    voice = NixVoice()
    speech_recognition = NixSpeechRecognition()
    recorder = PushToTalkRecorder()
    memory = load_memory()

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
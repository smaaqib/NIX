from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path

from piper import PiperVoice


PROJECT_ROOT = Path(__file__).resolve().parent.parent
VOICE_MODEL_PATH = PROJECT_ROOT / "voices" / "en_US-lessac-medium.onnx"


class NixVoice:
    """Loads Piper once and speaks NIX responses locally."""

    def __init__(self) -> None:
        if not VOICE_MODEL_PATH.exists():
            raise FileNotFoundError(
                f"Voice model not found: {VOICE_MODEL_PATH}\n"
                "Make sure the Piper voice is inside the NIX/voices folder."
            )

        print("NIX: Loading voice engine...")
        self.voice = PiperVoice.load(str(VOICE_MODEL_PATH))
        print("NIX: Voice engine ready.")

    def prepare_for_speech(self, text: str) -> str:
        """Polish text only for Piper's spoken delivery."""
        clean_text = text.strip()

        # Make Piper pronounce NIX as the name "Nix", not N-I-X.
        clean_text = clean_text.replace("NIX", "Nix")

        # Avoid an unnatural pause before "Master".
        clean_text = clean_text.replace(", Master", " Master")

        # Smooth common greeting and farewell phrasing.
        clean_text = clean_text.replace(
            "Hi Master, how can I help you?",
            "Hi Master. How can I help you?"
        )

        clean_text = clean_text.replace(
            "Hello Master, how can I help you?",
            "Hello Master. How can I help you?"
        )

        clean_text = clean_text.replace(
            "Goodbye Master, Nix is standing by.",
            "Goodbye Master. Nix is standing by."
        )

        return clean_text

    def speak(self, text: str) -> None:
        """Generate speech, play it with aplay, then remove temporary audio."""
        clean_text = self.prepare_for_speech(text)

        if not clean_text:
            return

        temp_audio_path: str | None = None

        try:
            with tempfile.NamedTemporaryFile(
                suffix=".wav",
                prefix="nix_",
                delete=False,
            ) as temporary_file:
                temp_audio_path = temporary_file.name

            with wave.open(temp_audio_path, "wb") as wav_file:
                self.voice.synthesize_wav(clean_text, wav_file)

            subprocess.run(
                ["aplay", "-q", temp_audio_path],
                check=True,
            )

        except FileNotFoundError:
            print("NIX voice error: 'aplay' was not found.")
            print("Install it with: sudo apt install alsa-utils")

        except subprocess.CalledProcessError:
            print("NIX voice error: Audio playback failed.")

        finally:
            if temp_audio_path is not None:
                audio_file = Path(temp_audio_path)

                if audio_file.exists():
                    audio_file.unlink()
from __future__ import annotations

import numpy as np
from faster_whisper import WhisperModel


WHISPER_MODEL_NAME = "base"
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"


class NixSpeechRecognition:
    """Offline speech-to-text using faster-whisper."""

    def __init__(self) -> None:
        print("NIX: Loading speech-recognition model...")
        self.model = WhisperModel(
            WHISPER_MODEL_NAME,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )
        print("NIX: Speech recognition ready.")

    def transcribe(self, audio: np.ndarray) -> str:
        """Convert 16 kHz mono microphone audio into English text."""
        if audio.size == 0:
            return ""

        segments, _info = self.model.transcribe(
            audio,
            language="en",
            beam_size=1,
            vad_filter=True,
            condition_on_previous_text=False,
        )

        return " ".join(segment.text.strip() for segment in segments).strip()
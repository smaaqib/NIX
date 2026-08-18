from __future__ import annotations

import threading
from typing import Final

import numpy as np
import sounddevice as sd
from pynput import keyboard


SAMPLE_RATE: Final = 16_000
CHANNELS: Final = 1
DTYPE: Final = "float32"
PUSH_TO_TALK_KEY: Final = keyboard.Key.alt_r


class PushToTalkRecorder:
    """Records microphone audio only while Right Alt is held down."""

    def __init__(self) -> None:
        self._recording = False
        self._audio_chunks: list[np.ndarray] = []

        self._recording_started = threading.Event()
        self._recording_finished = threading.Event()

        self._listener = keyboard.Listener(
            on_press=self._on_key_press,
            on_release=self._on_key_release,
        )
        self._listener.start()

    def _on_key_press(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        if key == PUSH_TO_TALK_KEY and not self._recording:
            self._audio_chunks = []
            self._recording_finished.clear()
            self._recording = True
            self._recording_started.set()

            print("\nNIX: Listening... release RIGHT ALT when you finish speaking.")

    def _on_key_release(self, key: keyboard.Key | keyboard.KeyCode | None) -> None:
        if key == PUSH_TO_TALK_KEY and self._recording:
            self._recording = False
            self._recording_finished.set()

    def _capture_audio(
        self,
        indata: np.ndarray,
        frames: int,
        time_info: object,
        status: sd.CallbackFlags,
    ) -> None:
        if status:
            print(f"\nAudio status: {status}")

        if self._recording:
            self._audio_chunks.append(indata.copy())

    def record_next_command(self) -> np.ndarray:
        """Wait for Right ALT, then record until Right ALT is released."""
        self._audio_chunks = []
        self._recording_started.clear()
        self._recording_finished.clear()

        print("\nNIX: Hold RIGHT ALT to speak.")

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=CHANNELS,
            dtype=DTYPE,
            callback=self._capture_audio,
        ):
            # Wait until Right Alt is pressed.
            self._recording_started.wait()

            # Then wait until Right Alt is released.
            self._recording_finished.wait()

        if not self._audio_chunks:
            return np.array([], dtype=np.float32)

        audio = np.concatenate(self._audio_chunks, axis=0)
        return audio.reshape(-1).astype(np.float32)

    def close(self) -> None:
        """Stop the background keyboard listener."""
        self._listener.stop()
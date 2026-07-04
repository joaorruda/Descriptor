"""Text-to-speech (TTS) using Meta's MMS-TTS Portuguese model.

The model is loaded a single time at application startup and reused by
every request — never reloaded per call.

Device note
-----------
TTS runs on the **CPU** on purpose. The model is small (~145M params) and
synthesises a sentence in about a second there, which keeps the scarce GPU
VRAM entirely available for the (much larger) vision model.
"""

from __future__ import annotations

import io
import logging
import wave
from typing import Final

import numpy as np
import torch
from transformers import AutoTokenizer, VitsModel

logger = logging.getLogger(__name__)

TTS_MODEL_NAME: Final[str] = "facebook/mms-tts-por"


class Speaker:
    """Encapsulates the MMS-TTS model and turns text into WAV audio."""

    def __init__(self, model_name: str = TTS_MODEL_NAME) -> None:
        self.model_name = model_name
        # Kept on CPU so it never competes for VRAM with the vision model.
        self.device = "cpu"
        logger.info("Loading TTS model %s on %s.", model_name, self.device)

        self.model = VitsModel.from_pretrained(model_name).to(self.device)
        self.model.eval()
        self.tokenizer = AutoTokenizer.from_pretrained(model_name)
        # Sampling rate the model was trained to output (Hz).
        self.sampling_rate: int = self.model.config.sampling_rate
        logger.info("TTS model ready (%d Hz).", self.sampling_rate)

        self._warmup()

    def _warmup(self) -> None:
        """Synthesize a short phrase once so the first real call is fast."""
        try:
            self.synthesize("Olá.")
            logger.info("TTS warmup complete.")
        except Exception:  # pragma: no cover - never block startup
            logger.warning("TTS warmup failed (ignored).", exc_info=True)

    @torch.inference_mode()
    def synthesize(self, text: str) -> bytes:
        """Synthesize ``text`` and return it as 16-bit PCM WAV bytes.

        Args:
            text: Text to speak, in Portuguese.

        Returns:
            The audio encoded as a mono 16-bit WAV file.
        """
        inputs = self.tokenizer(text, return_tensors="pt").to(self.device)
        # waveform shape: (1, num_samples), float32 in roughly [-1, 1].
        waveform = self.model(**inputs).waveform
        audio = waveform.squeeze().cpu().numpy()
        return _to_wav_bytes(audio, self.sampling_rate)


def _to_wav_bytes(audio: np.ndarray, sampling_rate: int) -> bytes:
    """Encode a float waveform as an in-memory mono 16-bit WAV file."""
    # Clip out-of-range samples and convert to signed 16-bit PCM.
    audio = np.clip(audio, -1.0, 1.0)
    pcm = (audio * 32767.0).astype("<i2")  # little-endian int16

    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wav_file:
        wav_file.setnchannels(1)          # mono
        wav_file.setsampwidth(2)          # 16 bits = 2 bytes
        wav_file.setframerate(sampling_rate)
        wav_file.writeframes(pcm.tobytes())
    return buffer.getvalue()

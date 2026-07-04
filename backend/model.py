"""Wrapper around the Qwen2-VL model used for scene description.

The model and processor are heavy artifacts and must be loaded a single time
during application startup — never on every request.

Model note
----------
The original brief targeted ``Qwen2.5-VL-3B-Instruct``. On a GPU with only
~2 GB of VRAM (e.g. a laptop MX-series card) the 3B model does not fit even
in 4-bit, because the vision tower stays in half precision. We therefore use
the smaller **Qwen2-VL-2B-Instruct**, which exposes the exact same processor
and chat-template API, so the inference logic is unchanged.
"""

from __future__ import annotations

import logging
from typing import Final

import torch
from PIL import Image
from transformers import AutoProcessor, Qwen2VLForConditionalGeneration

logger = logging.getLogger(__name__)

MODEL_NAME: Final[str] = "Qwen/Qwen2-VL-2B-Instruct"

# Cap the number of image pixels fed to the vision tower. Webcam frames are
# small anyway, and a lower cap keeps activations (and VRAM) under control on
# tiny GPUs. Qwen VL processors count pixels in multiples of a 28x28 patch.
MAX_IMAGE_PIXELS: Final[int] = 512 * 28 * 28  # ~= 640x630 px
MIN_IMAGE_PIXELS: Final[int] = 256 * 28 * 28

# Detailed prompt: rich description covering many aspects of the scene.
SYSTEM_PROMPT_DETAILED: Final[str] = (
    "Você é um assistente de IA que ajuda pessoas com deficiência visual.\n"
    "Descreva a cena com clareza.\n\n"
    "Mencione:\n"
    "- pessoas\n"
    "- objetos\n"
    "- posições\n"
    "- cores\n"
    "- ações\n"
    "- possíveis obstáculos\n"
    "- detalhes relevantes\n\n"
    "Use linguagem natural.\n"
    "Responda sempre em português do Brasil.\n"
    "Não invente coisas que não estão visíveis."
)

# Brief prompt: short, objective description — faster to generate and to
# read aloud. This is the default.
SYSTEM_PROMPT_BRIEF: Final[str] = (
    "Você é um assistente de IA que ajuda pessoas com deficiência visual.\n"
    "Descreva a cena de forma BREVE e objetiva, em no máximo 2 frases.\n"
    "Mencione apenas o essencial: pessoas, objetos principais e possíveis "
    "obstáculos.\n"
    "Use linguagem natural e responda sempre em português do Brasil.\n"
    "Não invente coisas que não estão visíveis."
)

# Token budget per detail level. The brief cap keeps generation short even
# if the model would otherwise ramble.
MAX_NEW_TOKENS = {"brief": 90, "detailed": 384}


def _try_build_quant_config():
    """Return a 4-bit ``BitsAndBytesConfig``, or ``None`` if bitsandbytes is
    unavailable on this platform (common on Windows without a wheel).

    ``llm_int8_enable_fp32_cpu_offload=True`` lets ``device_map="auto"``
    place the modules that do not fit in VRAM on the CPU instead of raising,
    which is exactly what a 2 GB GPU needs.
    """
    try:
        from transformers import BitsAndBytesConfig  # noqa: WPS433
    except ImportError:
        return None

    try:
        # Importing bitsandbytes upfront surfaces a broken install now,
        # with a clear message, instead of deep inside the model loader.
        import bitsandbytes  # noqa: F401, WPS433
    except (ImportError, OSError):
        return None

    return BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_compute_dtype=torch.float16,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
    )


class VisualDescriber:
    """Encapsulates the Qwen2-VL processor and model.

    A single instance is created at API startup and reused by every
    incoming request, avoiding the cost of reloading weights.

    Loading strategy:

    * **GPU with 4-bit quantization** (preferred when both CUDA and
      ``bitsandbytes`` are available) — the whole model is placed on the
      GPU. In 4-bit, Qwen2-VL-2B fits in ~2 GB of VRAM. We deliberately do
      *not* offload to CPU: the bitsandbytes 4-bit + accelerate offload path
      is currently buggy (meta-tensor error) on recent versions.
    * **GPU in float16** — used when quantization is unavailable; only fits
      on GPUs with enough VRAM to hold the whole model.
    * **CPU in float32** — always available; slow but functional.
    """

    def __init__(self, model_name: str = MODEL_NAME) -> None:
        self.model_name = model_name
        has_cuda = torch.cuda.is_available()

        if has_cuda:
            quant_config = _try_build_quant_config()
            if quant_config is not None:
                logger.info(
                    "Loading %s on CUDA with 4-bit quantization "
                    "(whole model on GPU).",
                    model_name,
                )
                # device_map={"": 0} forces every module onto GPU 0 — no
                # CPU offload, which avoids the buggy 4-bit offload path.
                self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                    model_name,
                    quantization_config=quant_config,
                    device_map={"": 0},
                )
                self.device = "cuda"
            else:
                logger.info(
                    "Loading %s on CUDA in float16 (bitsandbytes not "
                    "available).",
                    model_name,
                )
                self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                    model_name,
                    torch_dtype=torch.float16,
                    device_map="auto",
                )
                self.device = "cuda"
        else:
            logger.info("Loading %s on CPU (float32).", model_name)
            self.model = Qwen2VLForConditionalGeneration.from_pretrained(
                model_name,
                torch_dtype=torch.float32,
            )
            self.model.to("cpu")
            self.device = "cpu"

        self.model.eval()
        # Cap image resolution to keep vision-tower memory bounded.
        self.processor = AutoProcessor.from_pretrained(
            model_name,
            min_pixels=MIN_IMAGE_PIXELS,
            max_pixels=MAX_IMAGE_PIXELS,
        )
        logger.info("Model ready on device=%s.", self.device)

        # Warm up the CUDA/bitsandbytes kernels on a dummy image so the
        # first real request is fast instead of paying a one-off ~20s hit.
        if self.device == "cuda":
            self._warmup()

    def _warmup(self) -> None:
        """Run a tiny throwaway generation to compile lazy CUDA kernels."""
        try:
            dummy = Image.new("RGB", (64, 64), (0, 0, 0))
            self._generate(dummy, SYSTEM_PROMPT_BRIEF, max_new_tokens=1)
            logger.info("Warmup complete.")
        except Exception:  # pragma: no cover - never block startup
            logger.warning("Warmup failed (ignored).", exc_info=True)

    def describe(self, image: Image.Image, detail: str = "brief") -> str:
        """Generate a natural-language description of ``image``.

        Args:
            image: PIL image already decoded and in RGB mode.
            detail: ``"brief"`` (short, faster) or ``"detailed"`` (rich).
                Unknown values fall back to ``"brief"``.

        Returns:
            The model's textual description, stripped of whitespace.
        """
        if detail == "detailed":
            prompt = SYSTEM_PROMPT_DETAILED
        else:
            prompt = SYSTEM_PROMPT_BRIEF
            detail = "brief"
        return self._generate(image, prompt, MAX_NEW_TOKENS[detail])

    @torch.inference_mode()
    def _generate(
        self,
        image: Image.Image,
        prompt: str,
        max_new_tokens: int,
    ) -> str:
        """Run the model on ``image`` with ``prompt`` and decode the output."""
        # Chat-style message with a single image + our system-style prompt.
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": prompt},
                ],
            }
        ]

        # Render the chat template into a plain string that the tokenizer
        # understands, then combine with the pixel values.
        text = self.processor.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = self.processor(
            text=[text],
            images=[image],
            padding=True,
            return_tensors="pt",
        ).to(self.model.device)

        generated = self.model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
        )

        # Strip the prompt tokens so we only decode the new generation.
        trimmed = [
            out_ids[len(in_ids):]
            for in_ids, out_ids in zip(inputs.input_ids, generated)
        ]
        decoded = self.processor.batch_decode(
            trimmed,
            skip_special_tokens=True,
            clean_up_tokenization_spaces=False,
        )
        return decoded[0].strip()

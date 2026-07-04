"""FastAPI application exposing the /describe endpoint.

Run with:

    uvicorn app:app --reload
"""

from __future__ import annotations

import base64
import io
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from PIL import Image, UnidentifiedImageError

from model import VisualDescriber
from schemas import DescribeResponse
from tts import Speaker

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s :: %(message)s",
)
logger = logging.getLogger("visual-assistant")


# The heavy models are created inside the lifespan handler so their (slow)
# load happens exactly once when the server boots — never per request.
describer: VisualDescriber | None = None
speaker: Speaker | None = None


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Load the models on startup and release them on shutdown."""
    global describer, speaker
    logger.info("Starting up: loading vision model...")
    describer = VisualDescriber()
    logger.info("Loading TTS model...")
    speaker = Speaker()
    logger.info("Startup complete.")
    yield
    logger.info("Shutting down.")
    describer = None
    speaker = None


app = FastAPI(
    title="Visual Assistant API",
    description=(
        "Backend that turns a webcam frame into a natural-language "
        "description using Qwen2-VL."
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", tags=["meta"])
def health() -> dict[str, str]:
    """Lightweight probe so the frontend can detect that the API is up."""
    return {"status": "ok"}


@app.post(
    "/describe",
    response_model=DescribeResponse,
    tags=["inference"],
    summary="Describe the scene captured in an image.",
)
async def describe(
    image: UploadFile = File(...),
    detail: str = Form("brief"),
) -> DescribeResponse:
    """Generate a description of the uploaded image.

    The request must be ``multipart/form-data`` with a file field named
    ``image`` and an optional ``detail`` field (``"brief"`` or
    ``"detailed"``; defaults to ``"brief"``).
    """
    if describer is None:
        # Should never happen once startup finished, but we guard anyway
        # so the client gets a clean error instead of a stack trace.
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model is not ready yet.",
        )

    if not (image.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is not an image.",
        )

    raw = await image.read()
    try:
        pil_image = Image.open(io.BytesIO(raw)).convert("RGB")
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not decode the uploaded image.",
        ) from exc

    # Keep only the two supported detail levels; anything else is treated
    # as "brief" by the model.
    detail = detail if detail in ("brief", "detailed") else "brief"

    try:
        description = describer.describe(pil_image, detail=detail)
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Inference failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate description.",
        ) from exc

    # Synthesize speech for the description. A TTS failure must not break the
    # endpoint — we still return the text and simply omit the audio.
    audio_base64: str | None = None
    if speaker is not None and description:
        try:
            wav_bytes = speaker.synthesize(description)
            audio_base64 = base64.b64encode(wav_bytes).decode("ascii")
        except Exception:  # pragma: no cover - defensive
            logger.exception("TTS synthesis failed (returning text only)")

    return DescribeResponse(description=description, audio_base64=audio_base64)

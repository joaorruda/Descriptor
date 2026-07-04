"""Pydantic schemas used by the FastAPI backend."""

from pydantic import BaseModel, Field


class DescribeResponse(BaseModel):
    """Response body returned by the POST /describe endpoint."""

    description: str = Field(
        ...,
        description="Natural-language description of the submitted image.",
    )
    audio_base64: str | None = Field(
        default=None,
        description=(
            "Base64-encoded WAV of the description read aloud (TTS). "
            "Null if speech synthesis was unavailable."
        ),
    )
    audio_format: str = Field(
        default="audio/wav",
        description="MIME type of the decoded audio_base64 payload.",
    )

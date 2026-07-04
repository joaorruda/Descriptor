"""Streamlit UI for the Visual Assistant.

The user sees a webcam widget and a button. When the button is pressed
the captured frame is sent to the FastAPI backend, which returns a
textual description of the scene.
"""

from __future__ import annotations

import base64
import os

import requests
import streamlit as st

# --------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------- #

# The backend URL can be overridden with the VISUAL_ASSISTANT_BACKEND env
# variable so the frontend can talk to a remote API without code changes.
BACKEND_URL: str = os.getenv(
    "VISUAL_ASSISTANT_BACKEND",
    "http://127.0.0.1:8000",
).rstrip("/")

REQUEST_TIMEOUT_SECONDS: int = 180


# --------------------------------------------------------------------- #
# Backend calls
# --------------------------------------------------------------------- #

def backend_is_online() -> bool:
    """Return ``True`` if the backend answers the health probe."""
    try:
        response = requests.get(f"{BACKEND_URL}/health", timeout=3)
        return response.status_code == 200
    except requests.RequestException:
        return False


def request_description(
    image_bytes: bytes,
    detail: str = "brief",
) -> tuple[bool, str, bytes | None]:
    """Send ``image_bytes`` to the backend.

    Args:
        image_bytes: JPEG bytes of the captured frame.
        detail: ``"brief"`` (short, faster) or ``"detailed"`` (rich).

    Returns a ``(ok, message, audio)`` tuple:

    * ``ok`` is ``True`` when the backend produced a description; then
      ``message`` is that description and ``audio`` holds the WAV bytes of
      the description read aloud (or ``None`` if TTS was unavailable).
    * ``ok`` is ``False`` on failure; ``message`` is a user-friendly error
      and ``audio`` is ``None``.
    """
    try:
        response = requests.post(
            f"{BACKEND_URL}/describe",
            files={"image": ("frame.jpg", image_bytes, "image/jpeg")},
            data={"detail": detail},
            timeout=REQUEST_TIMEOUT_SECONDS,
        )
    except requests.ConnectionError:
        return False, "Não foi possível conectar ao servidor.", None
    except requests.RequestException:
        return False, "Erro ao gerar descrição.", None

    if response.status_code != 200:
        return False, "Erro ao gerar descrição.", None

    try:
        payload = response.json()
        description = payload.get("description", "").strip()
        audio_base64 = payload.get("audio_base64")
    except ValueError:
        return False, "Erro ao gerar descrição.", None

    if not description:
        return False, "Erro ao gerar descrição.", None

    # Decode the audio if the backend provided it; ignore a malformed value.
    audio: bytes | None = None
    if audio_base64:
        try:
            audio = base64.b64decode(audio_base64)
        except (ValueError, TypeError):
            audio = None

    return True, description, audio


# --------------------------------------------------------------------- #
# UI
# --------------------------------------------------------------------- #

st.set_page_config(
    page_title="Visual Assistant",
    page_icon="👁️",
    layout="centered",
)

# Small style tweak so the main column has comfortable side padding
# without touching the Streamlit theme.
st.markdown(
    """
    <style>
        .block-container { max-width: 780px; padding-top: 2.5rem; }
        div[data-testid="stCameraInput"] video { border-radius: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("👁️ Visual Assistant")
st.caption(
    "Assistente de acessibilidade que descreve, em linguagem natural, "
    "o que a câmera está vendo."
)

with st.expander("Sobre o projeto", expanded=False):
    st.markdown(
        """
        Este é um protótipo desenvolvido para a disciplina de
        **Inteligência Artificial**. A aplicação utiliza um modelo
        multimodal da família **Qwen2-VL** para descrever cenas
        captadas pela webcam e um modelo de voz (**MMS-TTS**) para ler a
        descrição em voz alta, com o objetivo de auxiliar pessoas com
        deficiência visual.
        """
    )

st.divider()

# --------------------------------------------------------------------- #
# Camera + action button
# --------------------------------------------------------------------- #

st.subheader("📷 Câmera")
st.write("Posicione a cena desejada e clique no botão abaixo.")

captured = st.camera_input(
    "Prévia da webcam",
    label_visibility="collapsed",
    key="camera",
)

# Detail level: "Breve" is faster to generate and to read aloud.
detail_label = st.radio(
    "Nível de detalhe",
    options=("Breve", "Detalhada"),
    index=0,
    horizontal=True,
    help="A descrição breve é gerada e lida em voz alta mais rápido.",
)
detail_value = "detailed" if detail_label == "Detalhada" else "brief"

describe_clicked = st.button(
    "Descrever Cena",
    type="primary",
    use_container_width=True,
    disabled=captured is None,
)

st.divider()

# --------------------------------------------------------------------- #
# Result
# --------------------------------------------------------------------- #

st.subheader("📝 Descrição gerada")

# Persist the last result so it survives Streamlit reruns.
if "last_description" not in st.session_state:
    st.session_state.last_description = ""
if "last_error" not in st.session_state:
    st.session_state.last_error = ""
if "last_audio" not in st.session_state:
    st.session_state.last_audio = None

if describe_clicked:
    st.session_state.last_error = ""

    if captured is None:
        # The button is disabled in this state, but we defend anyway.
        st.session_state.last_description = ""
        st.session_state.last_audio = None
        st.session_state.last_error = "Capture uma imagem antes de gerar a descrição."
    elif not backend_is_online():
        st.session_state.last_description = ""
        st.session_state.last_audio = None
        st.session_state.last_error = "Não foi possível conectar ao servidor."
    else:
        with st.spinner("Descrevendo a cena..."):
            ok, message, audio = request_description(
                captured.getvalue(), detail=detail_value
            )
        if ok:
            st.session_state.last_description = message
            st.session_state.last_audio = audio
            st.toast("Descrição gerada com sucesso!", icon="✅")
        else:
            st.session_state.last_description = ""
            st.session_state.last_audio = None
            st.session_state.last_error = message

if st.session_state.last_error:
    st.error(st.session_state.last_error)

if st.session_state.last_description:
    st.success("Cena descrita:")
    st.text_area(
        "Descrição",
        value=st.session_state.last_description,
        height=220,
        label_visibility="collapsed",
    )
    # Play the narration. autoplay makes it start right away — key for a
    # visually impaired user. The player also stays available to replay.
    if st.session_state.last_audio:
        st.markdown("🔊 **Ouvir descrição**")
        st.audio(
            st.session_state.last_audio,
            format="audio/wav",
            autoplay=True,
        )
    else:
        st.caption("🔇 Áudio indisponível para esta descrição.")
elif not st.session_state.last_error:
    st.info("Nenhuma descrição gerada ainda.")

st.divider()
st.caption(f"Backend: `{BACKEND_URL}`")

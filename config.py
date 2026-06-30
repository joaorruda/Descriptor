from dataclasses import dataclass

@dataclass(frozen=True)
class OllamaConfig:
    """Parâmetros de conexão e inferência do Ollama."""

    url: str = "http://localhost:11434/api/generate"
    model: str = "llava"
    prompt: str = "Describe what you see in this image in one or two sentences."
    timeout_seconds: int = 120
    num_predict: int = 40
    temperature: float = 0.2
    keep_alive: str = "30m"
    image_size: tuple = (320, 240)
    jpeg_quality: int = 60


@dataclass(frozen=True)
class UIConfig:
    """Parâmetros visuais e de comportamento da janela."""

    window_title: str = "Image Descriptor — Ollama"
    min_width: int = 720
    min_height: int = 620
    preview_width: int = 640
    preview_height: int = 380
    camera_fps: int = 30
    spinner_interval_ms: int = 100


OLLAMA = OllamaConfig()
UI = UIConfig()

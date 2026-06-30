import time
from dataclasses import dataclass
import requests
from config import OllamaConfig

class OllamaConnectionError(Exception):
    """Lançada quando o servidor Ollama não está acessível."""


class OllamaRequestError(Exception):
    """Lançada para qualquer outra falha na comunicação com o Ollama."""


@dataclass(frozen=True)
class DescriptionResult:
    """Resultado de uma chamada de descrição bem-sucedida."""

    text: str
    elapsed_seconds: float


class OllamaClient:
    def __init__(self, config: OllamaConfig):
        self._config = config

    def describe_image(self, image_base64: str) -> DescriptionResult:
        """Envia uma imagem (base64) para o modelo e retorna a descrição."""
        payload = {
            "model": self._config.model,
            "prompt": self._config.prompt,
            "images": [image_base64],
            "stream": False,
            "keep_alive": self._config.keep_alive,
            "options": {
                "num_predict": self._config.num_predict,
                "temperature": self._config.temperature,
            },
        }

        start_time = time.time()
        try:
            response = requests.post(
                self._config.url, json=payload, timeout=self._config.timeout_seconds
            )
            response.raise_for_status()
        except requests.exceptions.ConnectionError as exc:
            raise OllamaConnectionError(
                "Ollama não encontrado. Execute 'ollama serve' no terminal."
            ) from exc
        except requests.exceptions.RequestException as exc:
            raise OllamaRequestError(str(exc)) from exc

        elapsed = time.time() - start_time
        text = response.json().get("response", "Sem resposta.").strip()
        return DescriptionResult(text=text, elapsed_seconds=elapsed)

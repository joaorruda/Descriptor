from typing import Optional
import cv2
import numpy as np

class CameraError(Exception):
    """Lançada quando o dispositivo de câmera não pode ser aberto."""


class Camera:
    """Representa um único dispositivo de captura de vídeo."""

    def __init__(self, index: int = 0):
        self._index = index
        self._capture: Optional[cv2.VideoCapture] = None

    @property
    def is_open(self) -> bool:
        return self._capture is not None

    def open(self) -> None:
        """Abre o dispositivo. Lança CameraError em caso de falha."""
        capture = cv2.VideoCapture(self._index)
        if not capture.isOpened():
            capture.release()
            raise CameraError(f"Não foi possível abrir a câmera no índice {self._index}.")
        self._capture = capture

    def read(self) -> Optional[np.ndarray]:
        """Retorna o frame mais recente em BGR, ou None se indisponível."""
        if self._capture is None:
            return None
        success, frame = self._capture.read()
        return frame if success else None

    def release(self) -> None:
        """Libera o dispositivo, se estiver aberto. Seguro chamar múltiplas vezes."""
        if self._capture is not None:
            self._capture.release()
            self._capture = None

    def __enter__(self) -> "Camera":
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()

import base64
import io
from typing import Tuple
import cv2
import numpy as np
from PIL import Image, ImageTk


class ImageConverter:
    @staticmethod
    def frame_to_base64(frame: np.ndarray, size: Tuple[int, int], quality: int) -> str:
        """Redimensiona um frame BGR e o codifica como JPEG em base64."""
        small = cv2.resize(frame, size)
        rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
        buffer = io.BytesIO()
        Image.fromarray(rgb).save(buffer, format="JPEG", quality=quality)
        return base64.b64encode(buffer.getvalue()).decode("utf-8")

    @staticmethod
    def bgr_to_photoimage(frame: np.ndarray, max_size: Tuple[int, int]) -> ImageTk.PhotoImage:
        """Converte um frame BGR (OpenCV) em um PhotoImage pronto para Tkinter."""
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        image = Image.fromarray(rgb)
        image.thumbnail(max_size, Image.LANCZOS)
        return ImageTk.PhotoImage(image)

    @staticmethod
    def file_to_photoimage(path: str, max_size: Tuple[int, int]) -> ImageTk.PhotoImage:
        """Carrega uma imagem do disco e a converte em um PhotoImage."""
        image = Image.open(path)
        image.thumbnail(max_size, Image.LANCZOS)
        return ImageTk.PhotoImage(image)

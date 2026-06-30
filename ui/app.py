import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import cv2
from config import OLLAMA, UI
from core.camera import Camera, CameraError
from core.image_utils import ImageConverter
from core.ollama_client import OllamaClient, OllamaConnectionError, OllamaRequestError
from theme import PALETTE
from ui.spinner import Spinner
from ui.widgets.control_bar import ControlBar
from ui.widgets.description_panel import DescriptionPanel
from ui.widgets.preview_panel import PreviewPanel
from ui.widgets.title_bar import TitleBar

# Atraso (ms) antes de tentar abrir a câmera, dando tempo da janela renderizar.
CAMERA_AUTOSTART_DELAY_MS = 150
# Intervalo (ms) entre tentativas de captura do primeiro frame para a
# descrição automática inicial.
FIRST_FRAME_POLL_MS = 100


class ImageDescriptorApp(tk.Tk):
    """Janela Tkinter de topo: monta o layout e reage a eventos do usuário."""

    def __init__(self):
        super().__init__()
        self._configure_window()

        # Colaboradores (camada de domínio)
        self._camera = Camera()
        self._ollama = OllamaClient(OLLAMA)
        self._converter = ImageConverter()

        # Estado da aplicação
        self._current_frame = None     # frame ativo: carregado do disco ou da câmera
        self._camera_polling = False
        self._camera_job = None

        self._build_layout()
        self._spinner = Spinner(
            self, on_tick=self._on_spinner_tick, interval_ms=UI.spinner_interval_ms
        )

        self.protocol("WM_DELETE_WINDOW", self._on_close)

        # Liga a câmera e dispara a primeira descrição sem intervenção do usuário.
        self.after(CAMERA_AUTOSTART_DELAY_MS, self._launch_camera)

    # ── Construção da janela ─────────────────────────────────────────────

    def _configure_window(self) -> None:
        self.title(UI.window_title)
        self.configure(bg=PALETTE.bg)
        self.minsize(UI.min_width, UI.min_height)
        self.resizable(True, True)

    def _build_layout(self) -> None:
        TitleBar(self, model_name=OLLAMA.model).pack(fill=tk.X)

        self._preview = PreviewPanel(self)
        self._preview.pack(fill=tk.BOTH, expand=True, padx=20, pady=14)

        self._description = DescriptionPanel(self)
        self._description.pack(fill=tk.X, padx=20)

        self._controls = ControlBar(
            self,
            on_open_image=self._handle_open_image,
            on_describe=self._handle_describe,
        )
        self._controls.pack(fill=tk.X, padx=20, pady=14)

    # ── Câmera: início automático ────────────────────────────────────────

    def _launch_camera(self) -> None:
        """Abre a câmera automaticamente assim que a janela é exibida."""
        try:
            self._camera.open()
        except CameraError:
            self._preview.show_placeholder(
                "Nenhuma câmera encontrada.\n\nUse 'Abrir Imagem' para carregar um arquivo."
            )
            self._description.set_status("Câmera indisponível", color=PALETTE.red)
            return

        self._description.set_status("Câmera ativa  ·  Capturando o primeiro quadro…")
        self._resume_camera_feed()
        self.after(FIRST_FRAME_POLL_MS, self._wait_for_first_frame)

    def _wait_for_first_frame(self) -> None:
        """Aguarda o primeiro frame chegar do feed antes da descrição automática."""
        if self._current_frame is not None:
            self._handle_describe()
        elif self._camera.is_open:
            self.after(FIRST_FRAME_POLL_MS, self._wait_for_first_frame)

    # ── Fonte: arquivo de imagem ─────────────────────────────────────────

    def _handle_open_image(self) -> None:
        if self._camera.is_open:
            self._pause_camera_feed()
            self._camera.release()

        path = filedialog.askopenfilename(
            title="Selecione uma imagem",
            filetypes=[
                ("Imagens", "*.jpg *.jpeg *.png *.bmp *.webp *.tiff"),
                ("Todos os arquivos", "*.*"),
            ],
        )
        if not path:
            return

        frame = cv2.imread(path)
        if frame is None:
            messagebox.showerror("Erro", "Não foi possível carregar a imagem.")
            return

        self._current_frame = frame
        photo = self._converter.file_to_photoimage(
            path, (UI.preview_width, UI.preview_height)
        )
        self._preview.show_image(photo)

        self._description.set_description("—")
        self._description.set_status(f"Carregado: {os.path.basename(path)}")
        self._controls.set_describe_enabled(True)

    # ── Câmera ao vivo: feed contínuo ────────────────────────────────────

    def _resume_camera_feed(self) -> None:
        """Religa o polling do feed sem reabrir o dispositivo."""
        self._camera_polling = True
        self._poll_camera()

    def _pause_camera_feed(self) -> None:
        """Congela o feed mantendo o dispositivo aberto (usado durante a inferência)."""
        self._camera_polling = False
        if self._camera_job is not None:
            self.after_cancel(self._camera_job)
            self._camera_job = None

    def _poll_camera(self) -> None:
        """Lê um frame e reagenda a si mesma — roda inteiramente na thread principal."""
        if not self._camera_polling or not self._camera.is_open:
            return

        frame = self._camera.read()
        if frame is not None:
            self._current_frame = frame
            photo = self._converter.bgr_to_photoimage(
                frame, (UI.preview_width, UI.preview_height)
            )
            self._preview.show_image(photo)
            self._controls.set_describe_enabled(True)

        interval_ms = max(1, int(1000 / UI.camera_fps))
        self._camera_job = self.after(interval_ms, self._poll_camera)

    # ── Inferência ────────────────────────────────────────────────────────

    def _handle_describe(self) -> None:
        if self._current_frame is None:
            return

        # Captura o "momento estático" do vídeo: congela o feed no frame atual
        if self._camera.is_open:
            self._pause_camera_feed()
            photo = self._converter.bgr_to_photoimage(
                self._current_frame, (UI.preview_width, UI.preview_height)
            )
            self._preview.show_image(photo)

        self._controls.lock_during_inference()
        self._description.set_description("")
        self._spinner.start()

        # Snapshot isolado: a thread de fundo nunca deve tocar em estado da UI
        frame_snapshot = self._current_frame.copy()
        threading.Thread(
            target=self._run_inference, args=(frame_snapshot,), daemon=True
        ).start()

    def _run_inference(self, frame) -> None:
        """Executa em thread de fundo; toda atualização de UI passa por `after`."""
        try:
            image_b64 = self._converter.frame_to_base64(
                frame, OLLAMA.image_size, OLLAMA.jpeg_quality
            )
            result = self._ollama.describe_image(image_b64)
            self.after(0, self._on_inference_success, result.text, result.elapsed_seconds)
        except (OllamaConnectionError, OllamaRequestError) as exc:
            self.after(0, self._on_inference_failure, str(exc))
        except Exception as exc:  # rede de segurança para falhas inesperadas
            self.after(0, self._on_inference_failure, str(exc))

    def _on_inference_success(self, text: str, elapsed: float) -> None:
        self._spinner.stop()
        self._description.set_description(text)
        self._description.set_status(f"Concluído  ·  {elapsed:.2f}s", color=PALETTE.green)
        self._controls.unlock_after_inference()
        if self._camera.is_open:
            self._resume_camera_feed()

    def _on_inference_failure(self, message: str) -> None:
        self._spinner.stop()
        self._description.set_description(f"⚠  {message}")
        self._description.set_status("Falha na requisição", color=PALETTE.red)
        self._controls.unlock_after_inference()
        if self._camera.is_open:
            self._resume_camera_feed()

    def _on_spinner_tick(self, frame_char: str) -> None:
        self._description.set_status(f"{frame_char}  Aguardando resposta do Ollama…")

    # ── Ciclo de vida ─────────────────────────────────────────────────────

    def _on_close(self) -> None:
        """Garante que a câmera seja liberada antes da janela ser destruída."""
        self._pause_camera_feed()
        self._camera.release()
        self.destroy()

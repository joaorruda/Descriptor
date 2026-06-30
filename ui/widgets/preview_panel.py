import tkinter as tk

from theme import FONT_FAMILY, PALETTE


class PreviewPanel(tk.Frame):
    """Exibe um placeholder ou uma imagem, mantendo a referência ao PhotoImage."""

    PLACEHOLDER_TEXT = "Iniciando câmera…"

    def __init__(self, parent):
        super().__init__(parent, bg=PALETTE.surface)
        self._photo = None  # referência obrigatória para evitar garbage collection

        self._label = tk.Label(
            self,
            text=self.PLACEHOLDER_TEXT,
            font=(FONT_FAMILY, 12),
            bg=PALETTE.surface,
            fg=PALETTE.muted,
            pady=60,
        )
        self._label.pack(fill=tk.BOTH, expand=True)

    def show_image(self, photo_image) -> None:
        """Exibe um ImageTk.PhotoImage já pronto, substituindo o conteúdo atual."""
        self._photo = photo_image
        self._label.config(image=self._photo, text="", bg=PALETTE.surface, pady=0)

    def show_placeholder(self, text: str = None) -> None:
        """Volta ao estado vazio, opcionalmente com uma mensagem customizada."""
        self._photo = None
        self._label.config(
            image="",
            text=text or self.PLACEHOLDER_TEXT,
            fg=PALETTE.muted,
            bg=PALETTE.surface,
            pady=60,
        )

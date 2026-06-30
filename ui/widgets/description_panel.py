import tkinter as tk
from theme import FONT_FAMILY, PALETTE

class DescriptionPanel(tk.Frame):
    """Mostra o texto retornado pelo modelo e uma linha de status com cor variável."""

    def __init__(self, parent):
        super().__init__(parent, bg=PALETTE.bg)

        tk.Label(
            self,
            text="DESCRIÇÃO",
            font=(FONT_FAMILY, 8, "bold"),
            bg=PALETTE.bg,
            fg=PALETTE.muted,
        ).pack(anchor=tk.W, pady=(0, 4))

        self._text = tk.Text(
            self,
            height=4,
            wrap=tk.WORD,
            font=(FONT_FAMILY, 11),
            bg=PALETTE.overlay,
            fg=PALETTE.text,
            relief=tk.FLAT,
            padx=12,
            pady=10,
            state=tk.DISABLED,
            cursor="arrow",
        )
        self._text.pack(fill=tk.X)

        self._status_var = tk.StringVar(value="Iniciando câmera…")
        self._status_label = tk.Label(
            self,
            textvariable=self._status_var,
            font=(FONT_FAMILY, 9),
            bg=PALETTE.bg,
            fg=PALETTE.muted,
        )
        self._status_label.pack(anchor=tk.W, pady=(5, 0))

    def set_description(self, text: str) -> None:
        self._text.config(state=tk.NORMAL)
        self._text.delete("1.0", tk.END)
        self._text.insert("1.0", text)
        self._text.config(state=tk.DISABLED)

    def set_status(self, text: str, color: str = None) -> None:
        self._status_var.set(text)
        self._status_label.config(fg=color or PALETTE.muted)

import tkinter as tk
from typing import Callable
from theme import FONT_FAMILY, PALETTE

class ControlBar(tk.Frame):

    def __init__(
        self,
        parent,
        on_open_image: Callable[[], None],
        on_describe: Callable[[], None],
    ):
        super().__init__(parent, bg=PALETTE.bg)

        self.btn_open = tk.Button(
            self,
            text="Abrir Imagem",
            command=on_open_image,
            font=(FONT_FAMILY, 11),
            bg=PALETTE.overlay,
            fg=PALETTE.text,
            activebackground=PALETTE.overlay2,
            activeforeground=PALETTE.text,
            relief=tk.FLAT,
            padx=18,
            pady=8,
            cursor="hand2",
        )
        self.btn_open.pack(side=tk.LEFT, padx=(0, 20))

        tk.Frame(self, bg=PALETTE.overlay2, width=1).pack(side=tk.LEFT, fill=tk.Y, padx=(0, 20))

        self.btn_describe = tk.Button(
            self,
            text="Descrever",
            command=on_describe,
            font=(FONT_FAMILY, 11, "bold"),
            bg=PALETTE.blue,
            fg=PALETTE.bg,
            activebackground=PALETTE.blue_active,
            activeforeground=PALETTE.bg,
            relief=tk.FLAT,
            padx=24,
            pady=8,
            cursor="hand2",
            state=tk.DISABLED,
        )
        self.btn_describe.pack(side=tk.LEFT)

    # ── Transições de estado ─────────────────────────────────────────────

    def set_describe_enabled(self, enabled: bool) -> None:
        self.btn_describe.config(state=tk.NORMAL if enabled else tk.DISABLED)

    def lock_during_inference(self) -> None:
        """Desabilita os botões enquanto o modelo processa a imagem."""
        self.btn_describe.config(state=tk.DISABLED, text="Descrevendo…")
        self.btn_open.config(state=tk.DISABLED)

    def unlock_after_inference(self) -> None:
        """Restaura os botões ao término da inferência (sucesso ou falha)."""
        self.btn_describe.config(state=tk.NORMAL, text="Descrever")
        self.btn_open.config(state=tk.NORMAL)

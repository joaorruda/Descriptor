import tkinter as tk
from theme import FONT_FAMILY, PALETTE

class TitleBar(tk.Frame):
    """Faixa fixa no topo com o nome do app e o modelo em uso."""

    HEIGHT = 46

    def __init__(self, parent, model_name: str):
        super().__init__(parent, bg=PALETTE.mantle, height=self.HEIGHT)
        self.pack_propagate(False)

        tk.Label(
            self,
            text="Image Descriptor",
            font=(FONT_FAMILY, 13, "bold"),
            bg=PALETTE.mantle,
            fg=PALETTE.text,
            padx=20,
        ).pack(side=tk.LEFT, pady=12)

        tk.Label(
            self,
            text=f"Ollama  ·  {model_name}",
            font=(FONT_FAMILY, 9),
            bg=PALETTE.overlay,
            fg=PALETTE.subtext,
            padx=10,
            pady=3,
        ).pack(side=tk.RIGHT, padx=16, pady=12)

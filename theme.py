from dataclasses import dataclass

@dataclass(frozen=True)
class Palette:
    bg: str = "#1e1e2e"
    surface: str = "#181825"
    mantle: str = "#11111b"
    overlay: str = "#313244"
    overlay2: str = "#45475a"
    text: str = "#cdd6f4"
    subtext: str = "#a6adc8"
    muted: str = "#585b70"
    blue: str = "#89b4fa"
    blue_active: str = "#74c7ec"
    green: str = "#a6e3a1"
    red: str = "#f38ba8"
    yellow: str = "#f9e2af"


PALETTE = Palette()

FONT_FAMILY = "Helvetica"
SPINNER_FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

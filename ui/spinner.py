from typing import Callable
from theme import SPINNER_FRAMES

class Spinner:
    """Alterna entre quadros de animação usando `widget.after`."""

    def __init__(self, widget, on_tick: Callable[[str], None], interval_ms: int = 100):
        self._widget = widget
        self._on_tick = on_tick
        self._interval_ms = interval_ms
        self._frame_index = 0
        self._job = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        self._running = True
        self._frame_index = 0
        self._tick()

    def stop(self) -> None:
        self._running = False
        if self._job is not None:
            self._widget.after_cancel(self._job)
            self._job = None

    def _tick(self) -> None:
        if not self._running:
            return
        frame = SPINNER_FRAMES[self._frame_index % len(SPINNER_FRAMES)]
        self._on_tick(frame)
        self._frame_index += 1
        self._job = self._widget.after(self._interval_ms, self._tick)

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class HotkeyPort(QObject):
    triggered = Signal()

    def register(self, sequence: str) -> bool: ...
    def unregister(self) -> None: ...

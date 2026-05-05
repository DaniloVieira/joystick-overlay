from __future__ import annotations

import ctypes
import ctypes.wintypes
import threading
from typing import Optional

from PySide6.QtGui import QKeySequence, Qt

from platform_adapters.hotkey_port import HotkeyPort

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
WM_HOTKEY = 0x0312
_HOTKEY_ID = 1


def _qt_key_to_vk(qt_key: int) -> Optional[int]:
    # Letters and digits share the same code points as Windows VK codes
    if int(Qt.Key.Key_A) <= qt_key <= int(Qt.Key.Key_Z):
        return qt_key
    if int(Qt.Key.Key_0) <= qt_key <= int(Qt.Key.Key_9):
        return qt_key
    if int(Qt.Key.Key_F1) <= qt_key <= int(Qt.Key.Key_F12):
        return qt_key - int(Qt.Key.Key_F1) + 0x70
    return None


def _qt_mods_to_win(qt_mods) -> int:
    win_mods = 0
    if qt_mods & Qt.ControlModifier:
        win_mods |= MOD_CONTROL
    if qt_mods & Qt.AltModifier:
        win_mods |= MOD_ALT
    if qt_mods & Qt.ShiftModifier:
        win_mods |= MOD_SHIFT
    return win_mods


def _parse_sequence(sequence: str) -> Optional[tuple[int, int]]:
    """Returns (win_mods, vk) or None if the sequence can't be mapped."""
    ks = QKeySequence(sequence)
    if ks.isEmpty():
        return None
    key_combo = ks[0]
    if hasattr(key_combo, "key"):
        # PySide6 >= 6.2: ks[0] is QKeyCombination
        qt_key = int(key_combo.key())
        qt_mods = key_combo.keyboardModifiers()
    else:
        # Older API: ks[0] is an int
        combined = int(key_combo)
        qt_mods = Qt.KeyboardModifiers(combined & int(Qt.KeyboardModifierMask))
        qt_key = combined & ~int(Qt.KeyboardModifierMask)
    vk = _qt_key_to_vk(qt_key)
    if vk is None:
        return None
    return _qt_mods_to_win(qt_mods), vk


class Win32HotkeyAdapter(HotkeyPort):
    """HotkeyPort implementation using Windows RegisterHotKey.

    RegisterHotKey posts WM_HOTKEY to the calling thread's message queue, so
    both registration and polling happen inside a dedicated daemon thread. The
    triggered Signal is emitted cross-thread (Qt queues it to the main thread).
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._user32 = ctypes.windll.user32
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._registered = False

    def register(self, sequence: str) -> bool:
        self.unregister()
        if not sequence:
            return False
        parsed = _parse_sequence(sequence)
        if parsed is None:
            return False
        win_mods, vk = parsed
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._listener,
            args=(win_mods, vk),
            daemon=True,
            name="hotkey-listener",
        )
        self._thread.start()
        self._registered = True
        return True

    def unregister(self) -> None:
        if self._registered:
            self._stop_event.set()
            if self._thread and self._thread.is_alive():
                self._thread.join(timeout=1.0)
            self._thread = None
            self._registered = False

    def _listener(self, win_mods: int, vk: int) -> None:
        # RegisterHotKey from this thread → WM_HOTKEY is posted to this thread's queue
        if not self._user32.RegisterHotKey(None, _HOTKEY_ID, win_mods, vk):
            return
        msg = ctypes.wintypes.MSG()
        while not self._stop_event.is_set():
            # PeekMessageW returns immediately: non-zero if a message was retrieved
            if self._user32.PeekMessageW(ctypes.byref(msg), None, WM_HOTKEY, WM_HOTKEY, 1):
                if msg.message == WM_HOTKEY and msg.wParam == _HOTKEY_ID:
                    self.triggered.emit()
            else:
                self._stop_event.wait(0.02)  # ~50 Hz poll, yields CPU
        self._user32.UnregisterHotKey(None, _HOTKEY_ID)

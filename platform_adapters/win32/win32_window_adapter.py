import ctypes
import ctypes.wintypes

from platform_adapters.window_port import WindowPort

GWL_EXSTYLE = -20
WS_EX_LAYERED = 0x00080000
WS_EX_TRANSPARENT = 0x00000020


class Win32WindowAdapter(WindowPort):
    """Adapter: implementa WindowPort usando a Win32 API via ctypes."""

    def get_native_window_id(self, widget) -> int:
        return int(widget.winId())

    def set_click_through(self, window_id: int, enabled: bool) -> None:
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(window_id, GWL_EXSTYLE)
        if enabled:
            style |= WS_EX_LAYERED | WS_EX_TRANSPARENT
        else:
            style = (style & ~WS_EX_TRANSPARENT) | WS_EX_LAYERED
        user32.SetWindowLongW(window_id, GWL_EXSTYLE, style)

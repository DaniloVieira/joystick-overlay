import sys

from platform_adapters.hotkey_port import HotkeyPort
from platform_adapters.joystick_port import JoystickPort
from platform_adapters.window_port import WindowPort


def create_window_adapter() -> WindowPort:
    """Retorna o adapter de janela correto para a plataforma atual."""
    if sys.platform == "win32":
        from platform_adapters.win32.win32_window_adapter import Win32WindowAdapter
        return Win32WindowAdapter()
    # Futuro: elif sys.platform == "linux":
    #     from platform_adapters.x11.x11_window_adapter import X11WindowAdapter
    #     return X11WindowAdapter()
    raise NotImplementedError(
        f"Plataforma '{sys.platform}' ainda não é suportada. "
        "Contribuições para Linux X11 são bem-vindas."
    )


def create_joystick_adapter() -> JoystickPort:
    """Retorna o adapter de joystick correto para a plataforma atual."""
    if sys.platform == "win32":
        from platform_adapters.win32.win32_joystick_adapter import Win32JoystickAdapter
        return Win32JoystickAdapter()
    raise NotImplementedError(
        f"Plataforma '{sys.platform}' ainda não é suportada."
    )


def create_hotkey_adapter() -> HotkeyPort:
    """Retorna o adapter de hotkey global correto para a plataforma atual."""
    if sys.platform == "win32":
        from platform_adapters.win32.win32_hotkey_adapter import Win32HotkeyAdapter
        return Win32HotkeyAdapter()
    raise NotImplementedError(
        f"Plataforma '{sys.platform}' ainda não é suportada."
    )

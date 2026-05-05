# Joystick Overlay

A real-time joystick/gamepad input overlay for Windows. Displays axes, buttons, and D-pad inputs as visual elements directly on screen — useful for gameplay recording, streaming, or debugging controller input.

![Platform](https://img.shields.io/badge/platform-Windows-blue)
![Python](https://img.shields.io/badge/python-3.14%2B-blue)

## Features

- Transparent always-on-top overlay covering the full screen
- Visual elements: 1D bars, needles, 2D pads, button indicators
- Drag-and-drop element positioning (unlocked mode)
- Click-through when locked — doesn't interfere with your game
- Configuration UI to add, remove, and customize elements
- Supports DirectInput and XInput controllers via WinMM
- Hotkey to toggle overlay lock/unlock
- Builds to a standalone `.exe` with PyInstaller

## Requirements

- Windows 10/11
- Python 3.14+

## Installation

Run the setup script:

```bat
setup.bat
```

Or manually:

```bat
pip install -r requirements.txt
python create_icon.py
```

## Usage

```bat
python main.py
```

To build a standalone executable:

```bat
pyinstaller joystick_overlay.spec
```

The `.exe` will be in the `dist/` folder.

## Project Structure

```
├── main.py                  # Entry point
├── config.py                # Configuration load/save (JSON)
├── state.py                 # Shared application state
├── input_poller.py          # Joystick polling thread (60 Hz)
├── overlay/
│   ├── overlay_window.py    # Transparent overlay window
│   ├── hotkey_manager.py    # Global hotkey handling
│   └── elements/            # Visual element types (bar, needle, pad, button)
├── config_ui/               # Configuration UI windows
├── platform_adapters/       # Ports & Adapters — Win32 implementations
│   └── win32/               # WinMM joystick, Win32 window & hotkey adapters
├── assets/                  # Icons
├── requirements.txt
├── setup.bat
└── joystick_overlay.spec    # PyInstaller build spec
```

## Tech Stack

- **GUI:** PySide6 (Qt6)
- **Joystick input:** WinMM via ctypes (`joyGetPosEx`) — no external joystick library needed
- **Build:** PyInstaller

## Configuration

Configuration is stored at `%APPDATA%\JoystickOverlay\config.json`. Each overlay element stores its own device GUID, so the layout persists across sessions.

## License

MIT

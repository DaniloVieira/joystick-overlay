import threading
from dataclasses import dataclass, field


@dataclass
class DeviceState:
    axis_values: dict[int, float] = field(default_factory=dict)
    button_states: dict[int, bool] = field(default_factory=dict)
    connected: bool = False


class AppState:
    """Estado compartilhado entre o poller (escrita) e o overlay (leitura).

    Chaveado por device_guid para ser estável entre reconexões.
    """

    def __init__(self) -> None:
        self._devices: dict[str, DeviceState] = {}
        self._lock = threading.Lock()

    # --- escrita (chamada pelo JoystickPoller) ---

    def update(self, guid: str, axes: dict[int, float], buttons: dict[int, bool]) -> None:
        with self._lock:
            if guid not in self._devices:
                self._devices[guid] = DeviceState()
            dev = self._devices[guid]
            dev.axis_values = axes
            dev.button_states = buttons
            dev.connected = True

    def mark_disconnected(self, guid: str) -> None:
        with self._lock:
            if guid in self._devices:
                self._devices[guid].connected = False

    # --- leitura (chamada pelo OverlayWindow via paintEvent) ---

    def snapshot(self, guid: str) -> tuple[dict[int, float], dict[int, bool], bool]:
        """Retorna (axis_values, button_states, connected) para o guid informado."""
        with self._lock:
            dev = self._devices.get(guid)
            if dev is None:
                return {}, {}, False
            return dict(dev.axis_values), dict(dev.button_states), dev.connected

    def known_guids(self) -> list[str]:
        with self._lock:
            return list(self._devices.keys())

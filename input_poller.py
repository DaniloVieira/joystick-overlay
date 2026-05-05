from __future__ import annotations

import time
from typing import TYPE_CHECKING

from PySide6.QtCore import QThread, Signal

from platform_adapters.joystick_port import JoystickPort

if TYPE_CHECKING:
    from state import AppState


class JoystickPoller(QThread):
    data_updated = Signal()
    device_disconnected = Signal(str)
    device_reconnected = Signal(str)

    POLL_HZ = 60

    def __init__(self, state: "AppState", required_guids: set[str], adapter: JoystickPort) -> None:
        super().__init__()
        self._state = state
        self._required_guids = set(required_guids)
        self._adapter = adapter
        self._running = False

    def update_required_guids(self, guids: set[str]) -> None:
        self._required_guids = set(guids)

    def stop(self) -> None:
        self._running = False
        self.wait()

    def run(self) -> None:
        connected: set[str] = set()
        self._running = True

        while self._running:
            any_update = False

            for i in range(self._adapter.MAX_DEVICES):
                guid = self._adapter.guid_for_index(i)
                state = self._adapter.read_state(i)

                if state is None:
                    if guid in connected:
                        connected.discard(guid)
                        self._state.mark_disconnected(guid)
                        if guid in self._required_guids:
                            self.device_disconnected.emit(guid)
                    continue

                if guid not in connected:
                    connected.add(guid)
                    if guid in self._required_guids:
                        self.device_reconnected.emit(guid)

                self._state.update(guid, state["axes"], state["buttons"])
                any_update = True

            if any_update:
                self.data_updated.emit()

            time.sleep(1 / self.POLL_HZ)

from __future__ import annotations

from abc import ABC, abstractmethod


class JoystickPort(ABC):
    MAX_DEVICES: int = 16

    @abstractmethod
    def guid_for_index(self, index: int) -> str: ...

    @abstractmethod
    def enumerate(self) -> list[dict]:
        """Connected devices: [{name, guid, index, num_axes, num_buttons}]"""

    @abstractmethod
    def read_state(self, index: int) -> "dict | None":
        """Device state: {axes: {i: float}, buttons: {i: bool}} or None."""

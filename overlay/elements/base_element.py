from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

from PySide6.QtCore import QRect
from PySide6.QtGui import QPainter

if TYPE_CHECKING:
    from state import AppState


class OverlayElement(ABC):
    """Classe base para todos os elementos visuais do overlay."""

    def __init__(
        self,
        element_id: str,
        device_guid: str,
        device_name: str,
        x: int,
        y: int,
        width: int,
        height: int,
        color_active: str,
        color_inactive: str,
        name: str = "",
    ) -> None:
        self.id = element_id or str(uuid.uuid4())
        self.device_guid = device_guid
        self.device_name = device_name
        self.x = x
        self.y = y
        self.width = width
        self.height = height
        self.color_active = color_active
        self.color_inactive = color_inactive
        self.name = name

    # --- renderização ---

    def draw(self, painter: QPainter, state: "AppState", bg_alpha: int = 255) -> None:
        axes, buttons, connected = state.snapshot(self.device_guid)
        self._draw(painter, axes, buttons, connected, bg_alpha)

    @abstractmethod
    def _draw(
        self,
        painter: QPainter,
        axes: dict[int, float],
        buttons: dict[int, bool],
        connected: bool,
        bg_alpha: int = 255,
    ) -> None:
        """Implementado por cada subclasse."""

    # --- hit test para drag ---

    def hit_test(self, px: int, py: int) -> bool:
        return (
            self.x <= px <= self.x + self.width
            and self.y <= py <= self.y + self.height
        )

    def bounding_rect(self) -> QRect:
        return QRect(self.x, self.y, self.width, self.height)

    # --- serialização ---

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "type": self._type_name(),
            "name": self.name,
            "device_guid": self.device_guid,
            "device_name": self.device_name,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "color_active": self.color_active,
            "color_inactive": self.color_inactive,
        }

    @abstractmethod
    def _type_name(self) -> str:
        """Retorna o identificador de tipo para o JSON."""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "OverlayElement":
        from overlay.elements.pad_2d import Pad2DElement
        from overlay.elements.bar_1d import Bar1DElement
        from overlay.elements.button_indicator import ButtonIndicatorElement
        from overlay.elements.needle_1d import Needle1DElement

        registry = {
            "pad_2d": Pad2DElement,
            "bar_1d": Bar1DElement,
            "button_indicator": ButtonIndicatorElement,
            "needle_1d": Needle1DElement,
        }
        element_type = data.get("type", "")
        klass = registry.get(element_type)
        if klass is None:
            raise ValueError(f"Tipo de elemento desconhecido: '{element_type}'")
        return klass.from_dict(data)

    # --- descrição para a UI ---

    @abstractmethod
    def summary(self) -> str:
        """Linha de resumo exibida na lista da ConfigWindow."""

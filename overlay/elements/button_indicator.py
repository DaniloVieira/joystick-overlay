from __future__ import annotations

from typing import Any, Literal

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, Qt

from overlay.elements.base_element import OverlayElement


class ButtonIndicatorElement(OverlayElement):
    """Círculo ou quadrado que muda de cor quando um botão é pressionado."""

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
        button_index: int,
        shape: Literal["circle", "square"] = "circle",
        label: str = "",
        font_size: int = 0,
        name: str = "",
    ) -> None:
        super().__init__(
            element_id, device_guid, device_name,
            x, y, width, height, color_active, color_inactive, name,
        )
        self.button_index = button_index
        self.shape = shape
        self.label = label
        self.font_size = font_size

    def _type_name(self) -> str:
        return "button_indicator"

    def summary(self) -> str:
        label_part = f" [{self.label}]" if self.label else ""
        body = f"Botão {self.button_index}{label_part} ({self.device_name})"
        return f"[{self.name}] {body}" if self.name else body

    def _draw(
        self,
        painter: QPainter,
        axes: dict[int, float],
        buttons: dict[int, bool],
        connected: bool,
        bg_alpha: int = 255,
    ) -> None:
        painter.setRenderHint(QPainter.Antialiasing)

        pressed = connected and buttons.get(self.button_index, False)
        color = QColor(self.color_active if pressed else self.color_inactive)
        color.setAlpha(bg_alpha)

        rect = QRectF(self.x, self.y, self.width, self.height)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(color))

        if self.shape == "circle":
            painter.drawEllipse(rect)
        else:
            painter.drawRoundedRect(rect, 6, 6)

        # borda sutil
        border = QColor(self.color_active)
        border.setAlpha(160 if pressed else 80)
        painter.setPen(QPen(border, 2))
        painter.setBrush(Qt.NoBrush)
        if self.shape == "circle":
            painter.drawEllipse(rect.adjusted(1, 1, -1, -1))
        else:
            painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 6, 6)

        if self.label:
            label_color = QColor("#FFFFFF" if pressed else "#AAAAAA")
            painter.setPen(label_color)
            font = QFont()
            font.setPixelSize(self.font_size if self.font_size > 0 else max(10, min(self.width, self.height) // 2))
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(rect, Qt.AlignCenter, self.label)

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "button_index": self.button_index,
            "shape": self.shape,
            "label": self.label,
            "font_size": self.font_size,
        })
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "ButtonIndicatorElement":
        return cls(
            element_id=data.get("id", ""),
            device_guid=data.get("device_guid", ""),
            device_name=data.get("device_name", "Desconhecido"),
            x=int(data.get("x", 0)),
            y=int(data.get("y", 0)),
            width=int(data.get("width", 40)),
            height=int(data.get("height", 40)),
            color_active=data.get("color_active", "#00FF88"),
            color_inactive=data.get("color_inactive", "#114422"),
            button_index=int(data.get("button_index", 0)),
            shape=data.get("shape", "circle"),
            label=data.get("label", ""),
            font_size=int(data.get("font_size", 0)),
            name=data.get("name", ""),
        )

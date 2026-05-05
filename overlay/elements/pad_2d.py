from __future__ import annotations

from typing import Any

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, Qt

from overlay.elements.base_element import OverlayElement


class Pad2DElement(OverlayElement):
    """Quadrado com ponto móvel que representa dois eixos analógicos."""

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
        axis_x: int,
        axis_y: int,
        dead_zone: float = 0.05,
        label_x: str = "",
        label_y: str = "",
        label_font_size: int = 0,
        label_bold: bool = True,
        invert_x: bool = False,
        invert_y: bool = False,
        name: str = "",
    ) -> None:
        super().__init__(
            element_id, device_guid, device_name,
            x, y, width, height, color_active, color_inactive, name,
        )
        self.axis_x = axis_x
        self.axis_y = axis_y
        self.dead_zone = dead_zone
        self.label_x = label_x
        self.label_y = label_y
        self.label_font_size = label_font_size
        self.label_bold = label_bold
        self.invert_x = invert_x
        self.invert_y = invert_y

    def _type_name(self) -> str:
        return "pad_2d"

    def summary(self) -> str:
        body = f"Pad 2D — Eixo {self.axis_x}+{self.axis_y} ({self.device_name})"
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

        border_color = QColor(self.color_active)
        if not connected:
            border_color.setAlpha(80)

        # fundo
        bg = QColor(self.color_inactive)
        bg.setAlpha(bg_alpha)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bg))
        painter.drawRoundedRect(QRectF(self.x, self.y, self.width, self.height), 6, 6)

        # borda
        painter.setPen(QPen(border_color, 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(QRectF(self.x, self.y, self.width, self.height), 6, 6)

        # linhas de cruzeiro
        cx = self.x + self.width / 2
        cy = self.y + self.height / 2
        line_color = QColor(border_color)
        line_color.setAlpha(60)
        painter.setPen(QPen(line_color, 1))
        painter.drawLine(QPointF(self.x + 4, cy), QPointF(self.x + self.width - 4, cy))
        painter.drawLine(QPointF(cx, self.y + 4), QPointF(cx, self.y + self.height - 4))

        # labels de eixo
        font_size = self.label_font_size if self.label_font_size > 0 else max(7, int(min(self.width, self.height) * 0.09))
        font = QFont()
        font.setPixelSize(font_size)
        font.setBold(self.label_bold)
        painter.setFont(font)
        label_color = QColor(border_color)
        label_color.setAlpha(160)
        painter.setPen(label_color)

        shadow = QColor(0, 0, 0, 100)

        if self.label_x:
            painter.setPen(shadow)
            painter.drawText(
                QRectF(self.x + 1, self.y - font_size - 3, self.width, font_size + 4),
                Qt.AlignHCenter | Qt.AlignTop,
                self.label_x,
            )
            painter.setPen(label_color)
            painter.drawText(
                QRectF(self.x, self.y - font_size - 4, self.width, font_size + 4),
                Qt.AlignHCenter | Qt.AlignTop,
                self.label_x,
            )

        if self.label_y:
            painter.save()
            painter.translate(self.x - 6, self.y + self.height / 2)
            painter.rotate(-90)
            painter.setPen(shadow)
            painter.drawText(
                QRectF(-self.height / 2 + 1, -font_size + 1, self.height, font_size + 4),
                Qt.AlignHCenter | Qt.AlignTop,
                self.label_y,
            )
            painter.setPen(label_color)
            painter.drawText(
                QRectF(-self.height / 2, -font_size, self.height, font_size + 4),
                Qt.AlignHCenter | Qt.AlignTop,
                self.label_y,
            )
            painter.restore()

        if not connected:
            return

        raw_x = axes.get(self.axis_x, 0.0)
        raw_y = axes.get(self.axis_y, 0.0)

        # aplica dead zone e inversão
        val_x = 0.0 if abs(raw_x) < self.dead_zone else raw_x
        val_y = 0.0 if abs(raw_y) < self.dead_zone else raw_y
        if self.invert_x:
            val_x = -val_x
        if self.invert_y:
            val_y = -val_y

        padding = 10
        inner_w = self.width - padding * 2
        inner_h = self.height - padding * 2

        dot_x = self.x + padding + (val_x + 1.0) / 2.0 * inner_w
        dot_y = self.y + padding + (val_y + 1.0) / 2.0 * inner_h

        dot_r = min(self.width, self.height) * 0.08
        dot_color = QColor(self.color_active)

        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(dot_color))
        painter.drawEllipse(QPointF(dot_x, dot_y), dot_r, dot_r)

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "axis_x": self.axis_x,
            "axis_y": self.axis_y,
            "dead_zone": self.dead_zone,
            "label_x": self.label_x,
            "label_y": self.label_y,
            "label_font_size": self.label_font_size,
            "label_bold": self.label_bold,
            "invert_x": self.invert_x,
            "invert_y": self.invert_y,
        })
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Pad2DElement":
        return cls(
            element_id=data.get("id", ""),
            device_guid=data.get("device_guid", ""),
            device_name=data.get("device_name", "Desconhecido"),
            x=int(data.get("x", 0)),
            y=int(data.get("y", 0)),
            width=int(data.get("width", 120)),
            height=int(data.get("height", 120)),
            color_active=data.get("color_active", "#FFFFFF"),
            color_inactive=data.get("color_inactive", "#555555"),
            axis_x=int(data.get("axis_x", 0)),
            axis_y=int(data.get("axis_y", 1)),
            dead_zone=float(data.get("dead_zone", 0.05)),
            label_x=data.get("label_x", ""),
            label_y=data.get("label_y", ""),
            label_font_size=int(data.get("label_font_size", 0)),
            label_bold=bool(data.get("label_bold", True)),
            invert_x=bool(data.get("invert_x", False)),
            invert_y=bool(data.get("invert_y", False)),
            name=data.get("name", ""),
        )

from __future__ import annotations

from typing import Any, Literal

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, Qt

from overlay.elements.base_element import OverlayElement


class Needle1DElement(OverlayElement):
    """Trilho com linha indicadora que representa a posição de um eixo analógico."""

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
        axis_index: int,
        orientation: Literal["horizontal", "vertical"] = "vertical",
        range_min: float = -1.0,
        range_max: float = 1.0,
        invert: bool = False,
        line_width: int = 2,
        label: str = "",
        label_pos: Literal["top", "bottom", "left", "right"] = "top",
        label_font_size: int = 0,
        label_bold: bool = True,
        name: str = "",
    ) -> None:
        super().__init__(
            element_id, device_guid, device_name,
            x, y, width, height, color_active, color_inactive, name,
        )
        self.axis_index = axis_index
        self.orientation = orientation
        self.range_min = range_min
        self.range_max = range_max
        self.invert = invert
        self.line_width = line_width
        self.label = label
        self.label_pos = label_pos
        self.label_font_size = label_font_size
        self.label_bold = label_bold

    def _type_name(self) -> str:
        return "needle_1d"

    def summary(self) -> str:
        orient = "V" if self.orientation == "vertical" else "H"
        body = f"Linha {orient} — Eixo {self.axis_index} ({self.device_name})"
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

        bg_color = QColor(self.color_inactive)
        bg_color.setAlpha(bg_alpha)

        # fundo
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(QRectF(self.x, self.y, self.width, self.height), 6, 6)

        # borda (sempre visível)
        painter.setPen(QPen(border_color, 2))
        painter.setBrush(Qt.NoBrush)
        painter.drawRoundedRect(QRectF(self.x, self.y, self.width, self.height), 6, 6)

        # label
        if self.label:
            font_size = self.label_font_size if self.label_font_size > 0 else 9
            font = QFont()
            font.setPixelSize(font_size)
            font.setBold(self.label_bold)
            painter.setFont(font)
            lc = QColor(border_color)
            lc.setAlpha(160)
            shadow = QColor(0, 0, 0, 100)
            if self.label_pos == "top":
                painter.setPen(shadow)
                painter.drawText(
                    QRectF(self.x + 1, self.y - font_size - 3, self.width, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.setPen(lc)
                painter.drawText(
                    QRectF(self.x, self.y - font_size - 4, self.width, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
            elif self.label_pos == "bottom":
                painter.setPen(shadow)
                painter.drawText(
                    QRectF(self.x + 1, self.y + self.height + 5, self.width, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.setPen(lc)
                painter.drawText(
                    QRectF(self.x, self.y + self.height + 4, self.width, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
            elif self.label_pos == "left":
                painter.save()
                painter.translate(self.x - 6, self.y + self.height / 2)
                painter.rotate(-90)
                painter.setPen(shadow)
                painter.drawText(
                    QRectF(-self.height / 2 + 1, -font_size + 1, self.height, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.setPen(lc)
                painter.drawText(
                    QRectF(-self.height / 2, -font_size, self.height, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.restore()
            elif self.label_pos == "right":
                painter.save()
                painter.translate(self.x + self.width + 6, self.y + self.height / 2)
                painter.rotate(90)
                painter.setPen(shadow)
                painter.drawText(
                    QRectF(-self.height / 2 + 1, -font_size + 1, self.height, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.setPen(lc)
                painter.drawText(
                    QRectF(-self.height / 2, -font_size, self.height, font_size + 4),
                    Qt.AlignHCenter | Qt.AlignTop, self.label,
                )
                painter.restore()

        if not connected:
            return

        raw = axes.get(self.axis_index, self.range_min)
        span = self.range_max - self.range_min
        fraction = max(0.0, min(1.0, (raw - self.range_min) / span)) if span != 0 else 0.0

        needle_color = QColor(self.color_active)
        painter.setPen(QPen(needle_color, self.line_width))

        clip = QPainterPath()
        clip.addRoundedRect(QRectF(self.x, self.y, self.width, self.height), 6, 6)
        painter.save()
        painter.setClipPath(clip)

        if self.orientation == "vertical":
            t = fraction if self.invert else 1.0 - fraction
            ny = self.y + self.height * t
            painter.drawLine(QPointF(self.x, ny), QPointF(self.x + self.width, ny))
        else:
            t = 1.0 - fraction if self.invert else fraction
            nx = self.x + self.width * t
            painter.drawLine(QPointF(nx, self.y), QPointF(nx, self.y + self.height))

        painter.restore()

    def to_dict(self) -> dict[str, Any]:
        d = super().to_dict()
        d.update({
            "axis_index": self.axis_index,
            "orientation": self.orientation,
            "range_min": self.range_min,
            "range_max": self.range_max,
            "invert": self.invert,
            "line_width": self.line_width,
            "label": self.label,
            "label_pos": self.label_pos,
            "label_font_size": self.label_font_size,
            "label_bold": self.label_bold,
        })
        return d

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Needle1DElement":
        return cls(
            element_id=data.get("id", ""),
            device_guid=data.get("device_guid", ""),
            device_name=data.get("device_name", "Desconhecido"),
            x=int(data.get("x", 0)),
            y=int(data.get("y", 0)),
            width=int(data.get("width", 20)),
            height=int(data.get("height", 120)),
            color_active=data.get("color_active", "#FF4444"),
            color_inactive=data.get("color_inactive", "#442222"),
            axis_index=int(data.get("axis_index", 0)),
            orientation=data.get("orientation", "vertical"),
            range_min=float(data.get("range_min", -1.0)),
            range_max=float(data.get("range_max", 1.0)),
            invert=bool(data.get("invert", False)),
            line_width=int(data.get("line_width", 2)),
            label=data.get("label", ""),
            label_pos=data.get("label_pos", "top"),
            label_font_size=int(data.get("label_font_size", 0)),
            label_bold=bool(data.get("label_bold", True)),
            name=data.get("name", ""),
        )

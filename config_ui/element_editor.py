from __future__ import annotations

import uuid
from typing import Any, Optional

from PySide6.QtCore import QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from platform_adapters.joystick_port import JoystickPort


_STYLE = """
QDialog { background: #2b2b2b; color: #eee; }
QGroupBox { color: #aaa; border: 1px solid #444; border-radius: 4px; margin-top: 8px; padding-top: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; }
QLabel { color: #ccc; }
QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {
    background: #3c3c3c; color: #eee; border: 1px solid #555; border-radius: 3px; padding: 3px 6px;
}
QComboBox::drop-down { border: none; }
QPushButton {
    background: #4a4a4a; color: #eee; border: 1px solid #666; border-radius: 3px; padding: 5px 12px;
}
QPushButton:hover { background: #5a5a5a; }
QDialogButtonBox QPushButton { min-width: 80px; }
QTabWidget::pane { border: 1px solid #444; }
QTabBar::tab { background: #3c3c3c; color: #ccc; padding: 5px 12px; border: 1px solid #444; }
QTabBar::tab:selected { background: #2b2b2b; color: #fff; border-bottom: none; }
QScrollArea { background: #2b2b2b; border: none; }
"""

_BTN_INACTIVE = (
    "QPushButton { background: #3c3c3c; color: #aaa; border: 1px solid #555; "
    "border-radius: 3px; font-size: 10px; padding: 0px; }"
    "QPushButton:hover { background: #4a4a4a; }"
)
_BTN_ACTIVE = (
    "QPushButton { background: #3d6acc; color: #fff; border: 1px solid #5580dd; "
    "border-radius: 3px; font-size: 10px; padding: 0px; }"
    "QPushButton:hover { background: #4d7add; }"
)


class ColorButton(QPushButton):
    """Botão que abre o color picker e exibe a cor escolhida."""

    def __init__(self, initial_color: str = "#FFFFFF", parent=None) -> None:
        super().__init__(parent)
        self._color = initial_color
        self._update_display()
        self.clicked.connect(self._pick_color)

    def color(self) -> str:
        return self._color

    def set_color(self, color: str) -> None:
        self._color = color
        self._update_display()

    def _update_display(self) -> None:
        c = QColor(self._color)
        text_color = "#000" if c.lightness() > 128 else "#fff"
        self.setStyleSheet(
            f"background-color: {self._color}; color: {text_color}; "
            "border: 1px solid #888; border-radius: 3px; padding: 5px 12px;"
        )
        self.setText(self._color.upper())

    def _pick_color(self) -> None:
        color = QColorDialog.getColor(QColor(self._color), self, self.tr("Escolher cor"))
        if color.isValid():
            self.set_color(color.name())


class AxisBar(QWidget):
    """Barra horizontal que exibe valor normalizado [-1, +1]. Clique para atribuir."""

    def __init__(self, axis_idx: int, assign_callback, parent=None) -> None:
        super().__init__(parent)
        self._axis_idx = axis_idx
        self._assign_callback = assign_callback
        self._value: float = 0.0
        self.setFixedHeight(18)
        self.setMinimumWidth(80)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(self.tr("Clique para atribuir eixo {0}").format(axis_idx))

    def set_value(self, v: float) -> None:
        self._value = max(-1.0, min(1.0, v))
        self.update()

    def sizeHint(self) -> QSize:
        return QSize(120, 18)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        W = self.width()
        H = self.height()
        mid_x = W // 2

        painter.fillRect(self.rect(), QColor("#3c3c3c"))

        if self._value >= 0:
            fill_x = mid_x
            fill_w = int(self._value * (W - mid_x))
        else:
            fill_w = int(-self._value * mid_x)
            fill_x = mid_x - fill_w

        if fill_w > 0:
            painter.fillRect(QRect(fill_x, 2, fill_w, H - 4), QColor("#3d6acc"))

        painter.setPen(QPen(QColor("#888888"), 1))
        painter.drawLine(mid_x, 0, mid_x, H - 1)
        painter.end()

    def mousePressEvent(self, event) -> None:
        self._assign_callback(self._axis_idx)


class ElementEditorDialog(QDialog):
    """Dialog para criar ou editar um elemento do overlay."""

    element_confirmed = Signal(dict)

    def __init__(
        self,
        connected_devices: list[dict],
        joystick_adapter: JoystickPort,
        existing_data: Optional[dict[str, Any]] = None,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(
            self.tr("Adicionar elemento") if existing_data is None else self.tr("Editar elemento")
        )
        self.setMinimumWidth(750)
        self.setStyleSheet(_STYLE)
        self._devices = connected_devices
        self._joystick_adapter = joystick_adapter
        self._existing = existing_data
        self._new_id = str(uuid.uuid4())
        self._result_data: Optional[dict[str, Any]] = None
        self._axis_bars: list[AxisBar] = []
        self._btn_indicators: list[QPushButton] = []
        self._next_pad_axis: str = "x"
        self._monitor_timer = QTimer(self)
        self._monitor_timer.setInterval(33)
        self._monitor_timer.timeout.connect(self._update_monitor)
        self._build_ui()
        if existing_data:
            self._populate(existing_data)

    # --- resultado ---

    def get_element_data(self) -> Optional[dict[str, Any]]:
        return self._result_data

    # --- construção da UI ---

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(12)

        # ── colunas ──────────────────────────────────────────
        columns = QHBoxLayout()
        columns.setSpacing(12)

        # Coluna esquerda: Tipo, Mapeamento, Aparência
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(12)
        left_widget.setMinimumWidth(280)

        type_group = QGroupBox(self.tr("Tipo de elemento"))
        type_layout = QFormLayout(type_group)
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText(self.tr("Ex: Analógico esquerdo, Acelerador…"))
        type_layout.addRow(self.tr("Nome:"), self._name_edit)
        self._type_combo = QComboBox()
        self._type_combo.addItem(self.tr("Pad 2D (dois eixos)"), "pad_2d")
        self._type_combo.addItem(self.tr("Barra 1D (eixo único)"), "bar_1d")
        self._type_combo.addItem(self.tr("Indicador de botão"), "button_indicator")
        self._type_combo.addItem(self.tr("Linha 1D (agulha)"), "needle_1d")
        type_layout.addRow(self.tr("Tipo:"), self._type_combo)
        left_layout.addWidget(type_group)

        params_group = QGroupBox(self.tr("Mapeamento"))
        params_layout = QVBoxLayout(params_group)
        self._stack = QStackedWidget()
        self._stack.addWidget(self._build_pad2d_params())
        self._stack.addWidget(self._build_bar1d_params())
        self._stack.addWidget(self._build_button_params())
        self._stack.addWidget(self._build_needle1d_params())
        params_layout.addWidget(self._stack)
        left_layout.addWidget(params_group)
        self._type_combo.currentIndexChanged.connect(self._stack.setCurrentIndex)

        appear_group = QGroupBox(self.tr("Aparência"))
        appear_layout = QFormLayout(appear_group)
        self._width_spin = QSpinBox()
        self._width_spin.setRange(10, 800)
        self._width_spin.setValue(120)
        self._height_spin = QSpinBox()
        self._height_spin.setRange(10, 800)
        self._height_spin.setValue(120)
        size_row = QHBoxLayout()
        size_row.addWidget(self._width_spin)
        size_row.addWidget(QLabel("×"))
        size_row.addWidget(self._height_spin)
        appear_layout.addRow(self.tr("Tamanho (px):"), size_row)
        self._color_active = ColorButton("#FFFFFF")
        self._color_inactive = ColorButton("#555555")
        appear_layout.addRow(self.tr("Cor ativa:"), self._color_active)
        appear_layout.addRow(self.tr("Cor inativa:"), self._color_inactive)
        left_layout.addWidget(appear_group)
        left_layout.addStretch()

        # Coluna direita: Dispositivo + monitor ao vivo
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        dev_group = QGroupBox(self.tr("Dispositivo"))
        dev_inner = QVBoxLayout(dev_group)

        combo_row = QFormLayout()
        self._device_combo = QComboBox()
        self._refresh_device_list()
        combo_row.addRow(self.tr("Joystick:"), self._device_combo)
        dev_inner.addLayout(combo_row)

        self._device_info = QLabel("")
        self._device_info.setStyleSheet("color: #888; font-size: 11px;")
        dev_inner.addWidget(self._device_info)

        self._monitor_tabs = QTabWidget()
        self._monitor_tabs.setMinimumHeight(220)

        # Aba Eixos
        self._axes_scroll = QScrollArea()
        self._axes_scroll.setWidgetResizable(True)
        self._axes_container = QWidget()
        self._axes_container.setStyleSheet("background: #2b2b2b;")
        self._axes_layout = QVBoxLayout(self._axes_container)
        self._axes_layout.setSpacing(6)
        self._axes_layout.setContentsMargins(8, 8, 8, 8)
        self._axes_layout.addStretch()
        self._axes_scroll.setWidget(self._axes_container)
        self._monitor_tabs.addTab(self._axes_scroll, self.tr("Eixos"))

        # Aba Botões
        btns_tab = QWidget()
        btns_tab.setStyleSheet("background: #2b2b2b;")
        btns_outer = QVBoxLayout(btns_tab)
        btns_outer.setContentsMargins(8, 8, 8, 8)
        self._btns_grid = QGridLayout()
        self._btns_grid.setSpacing(4)
        btns_outer.addLayout(self._btns_grid)
        btns_outer.addStretch()
        self._monitor_tabs.addTab(btns_tab, self.tr("Botões"))

        dev_inner.addWidget(self._monitor_tabs)
        right_layout.addWidget(dev_group)

        # Conecta após todos os widgets de monitor existirem
        self._device_combo.currentIndexChanged.connect(self._on_device_changed)

        columns.addWidget(left_widget, stretch=3)
        columns.addWidget(right_widget, stretch=4)
        root.addLayout(columns, stretch=1)

        dialog_buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self._apply_btn = dialog_buttons.addButton(self.tr("Aplicar"), QDialogButtonBox.AcceptRole)
        self._apply_btn.clicked.connect(self._on_accept)
        dialog_buttons.rejected.connect(self.reject)
        root.addWidget(dialog_buttons)

        self._on_device_changed(0)

    def _build_pad2d_params(self) -> QWidget:
        w = QWidget()
        layout = QFormLayout(w)
        self._pad_axis_x = QSpinBox()
        self._pad_axis_x.setRange(0, 31)
        self._pad_axis_y = QSpinBox()
        self._pad_axis_y.setRange(0, 31)
        self._pad_axis_y.setValue(1)
        self._pad_deadzone = QDoubleSpinBox()
        self._pad_deadzone.setRange(0.0, 0.5)
        self._pad_deadzone.setSingleStep(0.01)
        self._pad_deadzone.setValue(0.05)
        self._pad_label_x = QLineEdit()
        self._pad_label_x.setPlaceholderText("ex: UP / DOWN")
        self._pad_label_y = QLineEdit()
        self._pad_label_y.setPlaceholderText("ex: LEFT / RIGHT")
        self._pad_label_font_size = QSpinBox()
        self._pad_label_font_size.setRange(0, 72)
        self._pad_label_font_size.setSpecialValueText("Auto")
        self._pad_label_bold = QCheckBox(self.tr("Negrito"))
        self._pad_label_bold.setChecked(True)
        self._pad_invert_x = QCheckBox(self.tr("Inverter eixo X"))
        self._pad_invert_y = QCheckBox(self.tr("Inverter eixo Y"))
        layout.addRow(self.tr("Eixo X:"), self._pad_axis_x)
        layout.addRow(self.tr("Eixo Y:"), self._pad_axis_y)
        layout.addRow(self.tr("Dead zone:"), self._pad_deadzone)
        layout.addRow("", self._pad_invert_x)
        layout.addRow("", self._pad_invert_y)
        layout.addRow(self.tr("Label eixo X (topo):"), self._pad_label_x)
        layout.addRow(self.tr("Label eixo Y (esquerda):"), self._pad_label_y)
        layout.addRow(self.tr("Tamanho da fonte:"), self._pad_label_font_size)
        layout.addRow("", self._pad_label_bold)
        return w

    def _build_bar1d_params(self) -> QWidget:
        w = QWidget()
        layout = QFormLayout(w)
        self._bar_axis = QSpinBox()
        self._bar_axis.setRange(0, 31)
        self._bar_orient = QComboBox()
        self._bar_orient.addItem(self.tr("Vertical"), "vertical")
        self._bar_orient.addItem(self.tr("Horizontal"), "horizontal")
        self._bar_min = QDoubleSpinBox()
        self._bar_min.setRange(-1.0, 1.0)
        self._bar_min.setSingleStep(0.1)
        self._bar_min.setValue(-1.0)
        self._bar_max = QDoubleSpinBox()
        self._bar_max.setRange(-1.0, 1.0)
        self._bar_max.setSingleStep(0.1)
        self._bar_max.setValue(1.0)
        self._bar_invert = QCheckBox(self.tr("Invertido"))
        self._bar_label = QLineEdit()
        self._bar_label.setPlaceholderText(self.tr("Ex: Acelerador"))
        self._bar_label_pos = QComboBox()
        self._bar_label_pos.addItem(self.tr("Cima"), "top")
        self._bar_label_pos.addItem(self.tr("Baixo"), "bottom")
        self._bar_label_pos.addItem(self.tr("Esquerda"), "left")
        self._bar_label_pos.addItem(self.tr("Direita"), "right")
        self._bar_label_font_size = QSpinBox()
        self._bar_label_font_size.setRange(0, 72)
        self._bar_label_font_size.setSpecialValueText("Auto")
        self._bar_label_bold = QCheckBox(self.tr("Negrito"))
        self._bar_label_bold.setChecked(True)
        layout.addRow(self.tr("Eixo:"), self._bar_axis)
        layout.addRow(self.tr("Orientação:"), self._bar_orient)
        layout.addRow(self.tr("Mínimo:"), self._bar_min)
        layout.addRow(self.tr("Máximo:"), self._bar_max)
        layout.addRow("", self._bar_invert)
        layout.addRow(self.tr("Label:"), self._bar_label)
        layout.addRow(self.tr("Posição:"), self._bar_label_pos)
        layout.addRow(self.tr("Tamanho da fonte:"), self._bar_label_font_size)
        layout.addRow("", self._bar_label_bold)
        return w

    def _build_button_params(self) -> QWidget:
        w = QWidget()
        layout = QFormLayout(w)
        self._btn_index = QSpinBox()
        self._btn_index.setRange(0, 63)
        self._btn_shape = QComboBox()
        self._btn_shape.addItem(self.tr("Círculo"), "circle")
        self._btn_shape.addItem(self.tr("Quadrado"), "square")
        self._btn_label = QLineEdit()
        self._btn_label.setMaxLength(10)
        self._btn_label.setPlaceholderText("Ex: A, B, X, Y")
        self._btn_font_size = QSpinBox()
        self._btn_font_size.setRange(0, 72)
        self._btn_font_size.setSpecialValueText("Auto")
        layout.addRow(self.tr("Botão:"), self._btn_index)
        layout.addRow(self.tr("Formato:"), self._btn_shape)
        layout.addRow(self.tr("Rótulo:"), self._btn_label)
        layout.addRow(self.tr("Tamanho da fonte:"), self._btn_font_size)
        return w

    def _build_needle1d_params(self) -> QWidget:
        w = QWidget()
        layout = QFormLayout(w)
        self._needle_axis = QSpinBox()
        self._needle_axis.setRange(0, 31)
        self._needle_orient = QComboBox()
        self._needle_orient.addItem(self.tr("Vertical"), "vertical")
        self._needle_orient.addItem(self.tr("Horizontal"), "horizontal")
        self._needle_min = QDoubleSpinBox()
        self._needle_min.setRange(-1.0, 1.0)
        self._needle_min.setSingleStep(0.1)
        self._needle_min.setValue(-1.0)
        self._needle_max = QDoubleSpinBox()
        self._needle_max.setRange(-1.0, 1.0)
        self._needle_max.setSingleStep(0.1)
        self._needle_max.setValue(1.0)
        self._needle_invert = QCheckBox(self.tr("Invertido"))
        self._needle_line_width = QSpinBox()
        self._needle_line_width.setRange(1, 20)
        self._needle_line_width.setValue(2)
        self._needle_label = QLineEdit()
        self._needle_label.setPlaceholderText("Ex: Pitch")
        self._needle_label_pos = QComboBox()
        self._needle_label_pos.addItem(self.tr("Cima"), "top")
        self._needle_label_pos.addItem(self.tr("Baixo"), "bottom")
        self._needle_label_pos.addItem(self.tr("Esquerda"), "left")
        self._needle_label_pos.addItem(self.tr("Direita"), "right")
        self._needle_label_font_size = QSpinBox()
        self._needle_label_font_size.setRange(0, 72)
        self._needle_label_font_size.setSpecialValueText("Auto")
        self._needle_label_bold = QCheckBox(self.tr("Negrito"))
        self._needle_label_bold.setChecked(True)
        layout.addRow(self.tr("Eixo:"), self._needle_axis)
        layout.addRow(self.tr("Orientação:"), self._needle_orient)
        layout.addRow(self.tr("Mínimo:"), self._needle_min)
        layout.addRow(self.tr("Máximo:"), self._needle_max)
        layout.addRow("", self._needle_invert)
        layout.addRow(self.tr("Espessura da linha:"), self._needle_line_width)
        layout.addRow(self.tr("Label:"), self._needle_label)
        layout.addRow(self.tr("Posição:"), self._needle_label_pos)
        layout.addRow(self.tr("Tamanho da fonte:"), self._needle_label_font_size)
        layout.addRow("", self._needle_label_bold)
        return w

    # --- monitor ao vivo ---

    def _rebuild_monitor(self, dev: Optional[dict]) -> None:
        # Limpa eixos (preserva o addStretch final)
        self._axis_bars.clear()
        while self._axes_layout.count() > 1:
            item = self._axes_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Limpa botões
        self._btn_indicators.clear()
        while self._btns_grid.count():
            item = self._btns_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if dev is None:
            return

        # Constrói linhas de eixo
        for i in range(dev["num_axes"]):
            row = QWidget()
            row.setStyleSheet("background: transparent;")
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(0, 0, 0, 0)
            row_layout.setSpacing(8)

            lbl = QLabel(self.tr("Eixo {0}").format(i))
            lbl.setFixedWidth(55)
            lbl.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            lbl.setStyleSheet("color: #bbb; font-size: 11px; background: transparent;")

            bar = AxisBar(i, self._assign_axis)
            row_layout.addWidget(lbl)
            row_layout.addWidget(bar)

            # Insere antes do stretch final
            self._axes_layout.insertWidget(self._axes_layout.count() - 1, row)
            self._axis_bars.append(bar)

        # Constrói indicadores de botão (8 por linha)
        COLS = 8
        for i in range(dev["num_buttons"]):
            btn = QPushButton(str(i))
            btn.setFixedSize(36, 28)
            btn.setStyleSheet(_BTN_INACTIVE)
            btn.clicked.connect(lambda checked=False, idx=i: self._assign_button(idx))
            self._btns_grid.addWidget(btn, i // COLS, i % COLS)
            self._btn_indicators.append(btn)

    def _update_monitor(self) -> None:
        dev = self._device_combo.currentData()
        if not dev:
            return
        state = self._joystick_adapter.read_state(dev["index"])
        if state is None:
            return

        for i, bar in enumerate(self._axis_bars):
            bar.set_value(state["axes"].get(i, 0.0))

        for i, btn in enumerate(self._btn_indicators):
            btn.setStyleSheet(_BTN_ACTIVE if state["buttons"].get(i, False) else _BTN_INACTIVE)

    # --- click-to-assign ---

    def _assign_axis(self, idx: int) -> None:
        etype = self._type_combo.currentData()
        if etype == "pad_2d":
            if self._next_pad_axis == "x":
                self._pad_axis_x.setValue(idx)
                self._next_pad_axis = "y"
            else:
                self._pad_axis_y.setValue(idx)
                self._next_pad_axis = "x"
        elif etype == "bar_1d":
            self._bar_axis.setValue(idx)
        elif etype == "needle_1d":
            self._needle_axis.setValue(idx)

    def _assign_button(self, idx: int) -> None:
        if self._type_combo.currentData() == "button_indicator":
            self._btn_index.setValue(idx)

    # --- helpers ---

    def _refresh_device_list(self) -> None:
        self._device_combo.clear()
        if not self._devices:
            self._device_combo.addItem(self.tr("Nenhum dispositivo detectado"), None)
            return
        for dev in self._devices:
            guid_short = dev["guid"][:8]
            label = f"{dev['name']} ({guid_short})"
            self._device_combo.addItem(label, dev)

    def _on_device_changed(self, index: int) -> None:
        dev = self._device_combo.currentData()
        if dev is None:
            self._device_info.setText(self.tr("Nenhum dispositivo"))
            self._rebuild_monitor(None)
            return
        self._device_info.setText(
            self.tr("{0} eixos · {1} botões").format(dev['num_axes'], dev['num_buttons'])
        )
        max_axis = max(0, dev["num_axes"] - 1)
        max_btn = max(0, dev["num_buttons"] - 1)
        for spin in (self._pad_axis_x, self._pad_axis_y):
            spin.setMaximum(max_axis)
        self._bar_axis.setMaximum(max_axis)
        self._needle_axis.setMaximum(max_axis)
        self._btn_index.setMaximum(max_btn)
        self._rebuild_monitor(dev)

    def _populate(self, data: dict[str, Any]) -> None:
        self._name_edit.setText(data.get("name", ""))
        type_map = {"pad_2d": 0, "bar_1d": 1, "button_indicator": 2, "needle_1d": 3}
        self._type_combo.setCurrentIndex(type_map.get(data.get("type", "pad_2d"), 0))

        guid = data.get("device_guid", "")
        for i in range(self._device_combo.count()):
            dev = self._device_combo.itemData(i)
            if dev and dev.get("guid") == guid:
                self._device_combo.setCurrentIndex(i)
                break

        self._width_spin.setValue(int(data.get("width", 120)))
        self._height_spin.setValue(int(data.get("height", 120)))
        self._color_active.set_color(data.get("color_active", "#FFFFFF"))
        self._color_inactive.set_color(data.get("color_inactive", "#555555"))

        etype = data.get("type")
        if etype == "pad_2d":
            self._pad_axis_x.setValue(int(data.get("axis_x", 0)))
            self._pad_axis_y.setValue(int(data.get("axis_y", 1)))
            self._pad_deadzone.setValue(float(data.get("dead_zone", 0.05)))
            self._pad_label_x.setText(data.get("label_x", ""))
            self._pad_label_y.setText(data.get("label_y", ""))
            self._pad_label_font_size.setValue(int(data.get("label_font_size", 0)))
            self._pad_label_bold.setChecked(bool(data.get("label_bold", True)))
            self._pad_invert_x.setChecked(bool(data.get("invert_x", False)))
            self._pad_invert_y.setChecked(bool(data.get("invert_y", False)))
        elif etype == "bar_1d":
            self._bar_axis.setValue(int(data.get("axis_index", 0)))
            orient_idx = 0 if data.get("orientation", "vertical") == "vertical" else 1
            self._bar_orient.setCurrentIndex(orient_idx)
            self._bar_min.setValue(float(data.get("range_min", -1.0)))
            self._bar_max.setValue(float(data.get("range_max", 1.0)))
            self._bar_invert.setChecked(bool(data.get("invert", False)))
            self._bar_label.setText(data.get("label", ""))
            pos_map = {"top": 0, "bottom": 1, "left": 2, "right": 3}
            self._bar_label_pos.setCurrentIndex(pos_map.get(data.get("label_pos", "top"), 0))
            self._bar_label_font_size.setValue(int(data.get("label_font_size", 0)))
            self._bar_label_bold.setChecked(bool(data.get("label_bold", True)))
        elif etype == "button_indicator":
            self._btn_index.setValue(int(data.get("button_index", 0)))
            shape_idx = 0 if data.get("shape", "circle") == "circle" else 1
            self._btn_shape.setCurrentIndex(shape_idx)
            self._btn_label.setText(data.get("label", ""))
            self._btn_font_size.setValue(int(data.get("font_size", 0)))
        elif etype == "needle_1d":
            self._needle_axis.setValue(int(data.get("axis_index", 0)))
            orient_idx = 0 if data.get("orientation", "vertical") == "vertical" else 1
            self._needle_orient.setCurrentIndex(orient_idx)
            self._needle_min.setValue(float(data.get("range_min", -1.0)))
            self._needle_max.setValue(float(data.get("range_max", 1.0)))
            self._needle_invert.setChecked(bool(data.get("invert", False)))
            self._needle_line_width.setValue(int(data.get("line_width", 2)))
            self._needle_label.setText(data.get("label", ""))
            pos_map = {"top": 0, "bottom": 1, "left": 2, "right": 3}
            self._needle_label_pos.setCurrentIndex(pos_map.get(data.get("label_pos", "top"), 0))
            self._needle_label_font_size.setValue(int(data.get("label_font_size", 0)))
            self._needle_label_bold.setChecked(bool(data.get("label_bold", True)))

    # --- timer lifecycle ---

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._monitor_timer.start()

    def closeEvent(self, event) -> None:
        self._monitor_timer.stop()
        super().closeEvent(event)

    # --- accept ---

    def _on_accept(self) -> None:
        dev = self._device_combo.currentData()
        if dev is None:
            return

        etype = self._type_combo.currentData()
        element_id = self._existing.get("id") if self._existing else self._new_id

        base: dict[str, Any] = {
            "id": element_id,
            "type": etype,
            "name": self._name_edit.text().strip(),
            "device_guid": dev["guid"],
            "device_name": dev["name"],
            "x": int(self._existing.get("x", 100)) if self._existing else 100,
            "y": int(self._existing.get("y", 100)) if self._existing else 100,
            "width": self._width_spin.value(),
            "height": self._height_spin.value(),
            "color_active": self._color_active.color(),
            "color_inactive": self._color_inactive.color(),
        }

        if etype == "pad_2d":
            base.update({
                "axis_x": self._pad_axis_x.value(),
                "axis_y": self._pad_axis_y.value(),
                "dead_zone": self._pad_deadzone.value(),
                "label_x": self._pad_label_x.text(),
                "label_y": self._pad_label_y.text(),
                "label_font_size": self._pad_label_font_size.value(),
                "label_bold": self._pad_label_bold.isChecked(),
                "invert_x": self._pad_invert_x.isChecked(),
                "invert_y": self._pad_invert_y.isChecked(),
            })
        elif etype == "bar_1d":
            base.update({
                "axis_index": self._bar_axis.value(),
                "orientation": self._bar_orient.currentData(),
                "range_min": self._bar_min.value(),
                "range_max": self._bar_max.value(),
                "invert": self._bar_invert.isChecked(),
                "label": self._bar_label.text(),
                "label_pos": self._bar_label_pos.currentData(),
                "label_font_size": self._bar_label_font_size.value(),
                "label_bold": self._bar_label_bold.isChecked(),
            })
        elif etype == "button_indicator":
            base.update({
                "button_index": self._btn_index.value(),
                "shape": self._btn_shape.currentData(),
                "label": self._btn_label.text().strip(),
                "font_size": self._btn_font_size.value(),
            })
        elif etype == "needle_1d":
            base.update({
                "axis_index": self._needle_axis.value(),
                "orientation": self._needle_orient.currentData(),
                "range_min": self._needle_min.value(),
                "range_max": self._needle_max.value(),
                "invert": self._needle_invert.isChecked(),
                "line_width": self._needle_line_width.value(),
                "label": self._needle_label.text(),
                "label_pos": self._needle_label_pos.currentData(),
                "label_font_size": self._needle_label_font_size.value(),
                "label_bold": self._needle_label_bold.isChecked(),
            })

        self._result_data = base
        self.element_confirmed.emit(base)

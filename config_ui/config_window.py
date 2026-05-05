from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSlider,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config_ui.element_editor import ElementEditorDialog
from config_ui.presets_tab import PresetsTab
from overlay.elements.base_element import OverlayElement
from platform_adapters.joystick_port import JoystickPort

if TYPE_CHECKING:
    from config import ConfigManager
    from overlay.overlay_window import OverlayWindow


_STYLE = """
QDialog, QWidget { background: #2b2b2b; color: #eee; }
QTabWidget::pane { border: 1px solid #444; }
QTabBar::tab { background: #3c3c3c; color: #ccc; padding: 6px 14px; border: 1px solid #444; }
QTabBar::tab:selected { background: #2b2b2b; color: #fff; border-bottom: none; }
QGroupBox { color: #aaa; border: 1px solid #444; border-radius: 4px; margin-top: 8px; padding-top: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; }
QLabel { color: #ccc; }
QListWidget { background: #1e1e1e; color: #eee; border: 1px solid #444; border-radius: 3px; }
QListWidget::item:selected { background: #3d6acc; }
QPushButton {
    background: #4a4a4a; color: #eee; border: 1px solid #666; border-radius: 3px; padding: 5px 12px;
}
QPushButton:hover { background: #5a5a5a; }
QSlider::groove:horizontal { height: 4px; background: #555; border-radius: 2px; }
QSlider::handle:horizontal { background: #3d6acc; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px; }

QDialogButtonBox QPushButton { min-width: 80px; }
"""


class ConfigWindow(QDialog):
    """Janela de configuração principal (não-transparente)."""

    overlay_updated = Signal()

    def __init__(
        self,
        config_manager: "ConfigManager",
        overlay: "OverlayWindow",
        joystick_adapter: JoystickPort,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(self.tr("Joystick Overlay — Configurações"))
        self.setMinimumSize(500, 420)
        self.setStyleSheet(_STYLE)
        self._config = config_manager
        self._overlay = overlay
        self._joystick_adapter = joystick_adapter
        self._devices: list[dict] = []
        self._build_ui()
        self._load_elements()

    # --- construção da UI ---

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        tabs = QTabWidget()
        tabs.addTab(self._build_elements_tab(), self.tr("Elementos"))
        tabs.addTab(self._build_appearance_tab(), self.tr("Aparência"))
        self._presets_tab = PresetsTab(self._config, self._overlay)
        self._presets_tab.preset_loaded.connect(self._on_preset_loaded)
        tabs.addTab(self._presets_tab, self.tr("Presets"))
        root.addWidget(tabs)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.close)
        root.addWidget(buttons)

    def _build_elements_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        # --- dispositivos ---
        dev_group = QGroupBox(self.tr("Dispositivos conectados"))
        dev_layout = QHBoxLayout(dev_group)
        self._dev_label = QLabel(self.tr("Clique em Atualizar para detectar joysticks"))
        self._dev_label.setWordWrap(True)
        self._dev_label.setStyleSheet("color: #aaa; font-size: 11px;")
        refresh_btn = QPushButton(self.tr("Atualizar"))
        refresh_btn.clicked.connect(self._refresh_devices)
        dev_layout.addWidget(self._dev_label, 1)
        dev_layout.addWidget(refresh_btn)
        layout.addWidget(dev_group)

        # --- lista de elementos ---
        elem_group = QGroupBox(self.tr("Elementos do overlay"))
        elem_layout = QVBoxLayout(elem_group)
        self._element_list = QListWidget()
        self._element_list.setMinimumHeight(140)
        elem_layout.addWidget(self._element_list)

        btn_row = QHBoxLayout()
        add_btn = QPushButton(self.tr("Adicionar"))
        edit_btn = QPushButton(self.tr("Editar"))
        remove_btn = QPushButton(self.tr("Remover"))
        add_btn.clicked.connect(self._add_element)
        edit_btn.clicked.connect(self._edit_element)
        remove_btn.clicked.connect(self._remove_element)
        btn_row.addWidget(add_btn)
        btn_row.addWidget(edit_btn)
        btn_row.addWidget(remove_btn)
        btn_row.addStretch()
        elem_layout.addLayout(btn_row)
        layout.addWidget(elem_group)

        hint = QLabel(self.tr(
            "Dica: com o overlay destravado, arraste os elementos diretamente na tela "
            "para posicioná-los. Botão direito sobre um elemento permite editar ou remover."
        ))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        layout.addWidget(hint)
        layout.addStretch()
        return w

    def _build_appearance_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        appear_group = QGroupBox(self.tr("Overlay"))
        appear_layout = QVBoxLayout(appear_group)

        opacity_row = QHBoxLayout()
        opacity_row.addWidget(QLabel(self.tr("Opacidade:")))
        self._opacity_slider = QSlider(Qt.Horizontal)
        self._opacity_slider.setRange(10, 100)
        self._opacity_slider.setValue(int(self._config.opacity * 100))
        self._opacity_label = QLabel(f"{int(self._config.opacity * 100)}%")
        self._opacity_slider.valueChanged.connect(self._on_opacity_changed)
        opacity_row.addWidget(self._opacity_slider, 1)
        opacity_row.addWidget(self._opacity_label)
        appear_layout.addLayout(opacity_row)

        bg_alpha_row = QHBoxLayout()
        bg_alpha_row.addWidget(QLabel(self.tr("Opacidade do fundo:")))
        self._bg_alpha_slider = QSlider(Qt.Horizontal)
        self._bg_alpha_slider.setRange(0, 100)
        self._bg_alpha_slider.setValue(int(self._config.bg_alpha / 255 * 100))
        self._bg_alpha_label = QLabel(f"{int(self._config.bg_alpha / 255 * 100)}%")
        self._bg_alpha_slider.valueChanged.connect(self._on_bg_alpha_changed)
        bg_alpha_row.addWidget(self._bg_alpha_slider, 1)
        bg_alpha_row.addWidget(self._bg_alpha_label)
        appear_layout.addLayout(bg_alpha_row)

        lock_note = QLabel(self.tr(
            "Para travar/destravar o overlay use o ícone na bandeja do sistema (System Tray)."
        ))
        lock_note.setWordWrap(True)
        lock_note.setStyleSheet("color: #888; font-size: 11px;")
        appear_layout.addWidget(lock_note)

        layout.addWidget(appear_group)
        layout.addStretch()
        return w

    # --- lógica ---

    def _refresh_devices(self) -> None:
        self._devices = self._joystick_adapter.enumerate()
        if self._devices:
            names = " · ".join(d["name"] for d in self._devices)
            self._dev_label.setText(
                self.tr("{0} dispositivo(s): {1}").format(len(self._devices), names)
            )
        else:
            self._dev_label.setText(self.tr("Nenhum joystick detectado."))

    def _load_elements(self) -> None:
        self._element_list.clear()
        for el_data in self._config.data.get("elements", []):
            try:
                el = OverlayElement.from_dict(el_data)
                item = QListWidgetItem(el.summary())
                item.setData(Qt.UserRole, el_data)
                self._element_list.addItem(item)
            except ValueError:
                pass

    def _add_element(self) -> None:
        if not self._devices:
            self._refresh_devices()
        if not self._devices:
            QMessageBox.warning(self, self.tr("Sem dispositivos"), self.tr("Nenhum joystick detectado."))
            return

        dialog = ElementEditorDialog(self._devices, self._joystick_adapter, parent=self)
        dialog.element_confirmed.connect(self._on_element_upserted)
        dialog.open()

    def _on_element_upserted(self, data: dict) -> None:
        existing = {el.get("id"): el for el in self._config.data.get("elements", [])}
        if data["id"] in existing:
            data["x"] = existing[data["id"]].get("x", data["x"])
            data["y"] = existing[data["id"]].get("y", data["y"])
            self._config.update_element(data)
            self._overlay.refresh_element(data)
        else:
            self._config.add_element(data)
            self._overlay.add_element(OverlayElement.from_dict(data))
        self._load_elements()

    def _edit_element(self) -> None:
        item = self._element_list.currentItem()
        if item is None:
            return
        existing = item.data(Qt.UserRole)

        if not self._devices:
            self._refresh_devices()

        dialog = ElementEditorDialog(self._devices, self._joystick_adapter, existing_data=existing, parent=self)
        dialog.element_confirmed.connect(self._on_element_edited)
        dialog.open()

    def _on_element_edited(self, data: dict) -> None:
        for el in self._config.data.get("elements", []):
            if el.get("id") == data["id"]:
                data["x"] = el.get("x", data["x"])
                data["y"] = el.get("y", data["y"])
                break
        self._config.update_element(data)
        self._overlay.refresh_element(data)
        self._load_elements()

    def _remove_element(self) -> None:
        item = self._element_list.currentItem()
        if item is None:
            return
        data = item.data(Qt.UserRole)
        answer = QMessageBox.question(
            self,
            self.tr("Remover elemento"),
            self.tr("Remover este elemento?\n{0}").format(OverlayElement.from_dict(data).summary()),
        )
        if answer != QMessageBox.Yes:
            return
        self._config.remove_element(data["id"])
        self._overlay.remove_element(data["id"])
        self._load_elements()

    def _on_opacity_changed(self, value: int) -> None:
        self._opacity_label.setText(f"{value}%")
        opacity = value / 100.0
        self._config.opacity = opacity
        self._overlay.setWindowOpacity(opacity)

    def _on_bg_alpha_changed(self, value: int) -> None:
        self._bg_alpha_label.setText(f"{value}%")
        self._config.bg_alpha = int(value / 100 * 255)
        self._overlay.update()

    def _on_preset_loaded(self) -> None:
        self._load_elements()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._load_elements()
        self._refresh_devices()
        self._presets_tab.refresh()

from __future__ import annotations

from typing import TYPE_CHECKING

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

if TYPE_CHECKING:
    from config import ConfigManager
    from overlay.overlay_window import OverlayWindow


class PresetsTab(QWidget):
    preset_loaded = Signal()

    def __init__(
        self,
        config_manager: "ConfigManager",
        overlay: "OverlayWindow",
        parent=None,
    ) -> None:
        super().__init__(parent)
        self._config = config_manager
        self._overlay = overlay
        self._build_ui()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)

        # --- presets salvos ---
        saved_group = QGroupBox(self.tr("Presets salvos"))
        saved_layout = QVBoxLayout(saved_group)

        self._preset_list = QListWidget()
        self._preset_list.setMinimumHeight(160)
        saved_layout.addWidget(self._preset_list)

        btn_row = QHBoxLayout()
        self._load_btn = QPushButton(self.tr("Carregar"))
        self._rename_btn = QPushButton(self.tr("Renomear"))
        self._delete_btn = QPushButton(self.tr("Excluir"))
        self._load_btn.clicked.connect(self._load_preset)
        self._rename_btn.clicked.connect(self._rename_preset)
        self._delete_btn.clicked.connect(self._delete_preset)
        btn_row.addWidget(self._load_btn)
        btn_row.addWidget(self._rename_btn)
        btn_row.addWidget(self._delete_btn)
        btn_row.addStretch()
        saved_layout.addLayout(btn_row)
        root.addWidget(saved_group)

        # --- salvar preset atual ---
        save_group = QGroupBox(self.tr("Salvar elementos atuais como preset"))
        save_layout = QHBoxLayout(save_group)
        self._name_edit = QLineEdit()
        self._name_edit.setPlaceholderText(self.tr("Nome do preset (ex: Gran Turismo 7)"))
        save_btn = QPushButton(self.tr("Salvar"))
        save_btn.clicked.connect(self._save_preset)
        save_layout.addWidget(self._name_edit, 1)
        save_layout.addWidget(save_btn)
        root.addWidget(save_group)

        hint = QLabel(self.tr(
            "Ao carregar um preset, os elementos atuais são substituídos. "
            "O preset em si não é alterado."
        ))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #888; font-size: 11px;")
        root.addWidget(hint)
        root.addStretch()

        self.refresh()

    def refresh(self) -> None:
        self._preset_list.clear()
        for name in self._config.list_presets():
            self._preset_list.addItem(name)

    # --- ações ---

    def _save_preset(self) -> None:
        name = self._name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, self.tr("Nome inválido"), self.tr("Informe um nome para o preset."))
            return
        if name in self._config.list_presets():
            answer = QMessageBox.question(
                self, self.tr("Substituir preset"),
                self.tr("Preset '{0}' já existe. Substituir?").format(name),
            )
            if answer != QMessageBox.Yes:
                return
        self._config.save_preset(name)
        self._name_edit.clear()
        self.refresh()

    def _load_preset(self) -> None:
        item = self._preset_list.currentItem()
        if item is None:
            return
        name = item.text()
        answer = QMessageBox.question(
            self, self.tr("Carregar preset"),
            self.tr("Carregar preset '{0}'?\nOs elementos atuais serão substituídos.").format(name),
        )
        if answer != QMessageBox.Yes:
            return
        self._config.load_preset(name)
        self._overlay.reload_elements(self._config)
        self.preset_loaded.emit()

    def _rename_preset(self) -> None:
        item = self._preset_list.currentItem()
        if item is None:
            return
        old_name = item.text()
        new_name, ok = QInputDialog.getText(
            self, self.tr("Renomear preset"), self.tr("Novo nome:"), text=old_name,
        )
        if not ok:
            return
        new_name = new_name.strip()
        if not new_name:
            return
        if not self._config.rename_preset(old_name, new_name):
            QMessageBox.warning(
                self, self.tr("Erro"),
                self.tr("Não foi possível renomear: '{0}' já existe.").format(new_name),
            )
        self.refresh()

    def _delete_preset(self) -> None:
        item = self._preset_list.currentItem()
        if item is None:
            return
        name = item.text()
        answer = QMessageBox.question(
            self, self.tr("Excluir preset"),
            self.tr("Excluir o preset '{0}'? Esta ação não pode ser desfeita.").format(name),
        )
        if answer == QMessageBox.Yes:
            self._config.delete_preset(name)
            self.refresh()

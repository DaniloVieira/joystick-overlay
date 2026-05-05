"""Joystick Overlay — ponto de entrada."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QLocale, Qt, QTranslator
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from config import ConfigManager
from config_ui.config_window import ConfigWindow
from input_poller import JoystickPoller
from overlay.overlay_window import OverlayWindow
from platform_adapters.factory import create_hotkey_adapter, create_joystick_adapter, create_window_adapter
from state import AppState


def _asset(name: str) -> str:
    here = Path(__file__).parent
    return str(here / "assets" / name)


def _collect_required_guids(config: ConfigManager) -> set[str]:
    guids = set()
    for el in config.data.get("elements", []):
        guid = el.get("device_guid")
        if guid:
            guids.add(guid)
    return guids


def main() -> None:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # o overlay fechar não encerra o app

    translator = QTranslator()
    locale = QLocale.system().name()
    qm_path = Path(__file__).parent / "translations" / f"{locale}.qm"
    if qm_path.exists():
        translator.load(str(qm_path))
        app.installTranslator(translator)

    _t = lambda s: QCoreApplication.translate("MainWindow", s)

    # --- wiring das dependências ---
    platform_adapter = create_window_adapter()
    joystick_adapter = create_joystick_adapter()
    app_state = AppState()
    config_mgr = ConfigManager()

    # overlay
    overlay = OverlayWindow(app_state, platform_adapter)
    overlay.load_from_config(config_mgr)
    overlay.show()
    overlay.init_platform()

    # poller de joystick
    required_guids = _collect_required_guids(config_mgr)
    poller = JoystickPoller(app_state, required_guids, joystick_adapter)
    poller.data_updated.connect(overlay.on_data_updated, Qt.QueuedConnection)

    def _sync_poller_guids() -> None:
        guids = _collect_required_guids(config_mgr)
        poller.update_required_guids(guids)
        if guids and not poller.isRunning():
            poller.start()

    # sincroniza GUIDs do poller sempre que elementos forem modificados no overlay
    overlay.elements_changed.connect(_sync_poller_guids)

    if required_guids:
        poller.start()

    # janela de config (lazy — criada na primeira abertura)
    _config_window: list[ConfigWindow] = []

    def open_config() -> None:
        if not _config_window:
            win = ConfigWindow(config_mgr, overlay, joystick_adapter)
            win.finished.connect(lambda: _config_window.clear())
            _config_window.append(win)
        _config_window[0].show()
        _config_window[0].raise_()
        _config_window[0].activateWindow()

    # hotkey global para mostrar/esconder overlay
    hotkey_adapter = create_hotkey_adapter()
    hotkey_adapter.triggered.connect(overlay.toggle_visibility)
    if config_mgr.hotkey:
        hotkey_adapter.register(config_mgr.hotkey)

    overlay.open_config_requested.connect(open_config)

    # --- System Tray ---
    icon_path = _asset("icon.ico")
    tray_icon = QSystemTrayIcon(app)
    if Path(icon_path).exists():
        tray_icon.setIcon(QIcon(icon_path))
    else:
        tray_icon.setIcon(app.style().standardIcon(
            app.style().StandardPixmap.SP_ComputerIcon
        ))
    tray_icon.setToolTip("Joystick Overlay")

    tray_menu = QMenu()
    tray_menu.setStyleSheet(
        "QMenu { background: #2b2b2b; color: #eee; border: 1px solid #555; }"
        "QMenu::item:selected { background: #444; }"
    )

    action_config = tray_menu.addAction(_t("Configurações"))
    action_config.triggered.connect(open_config)

    tray_menu.addSeparator()

    action_hide = tray_menu.addAction(_t("Esconder overlay"))

    def _on_hide_toggled() -> None:
        overlay.toggle_visibility()
        action_hide.setText(_t("Mostrar overlay") if not overlay.isVisible() else _t("Esconder overlay"))

    action_hide.triggered.connect(_on_hide_toggled)

    action_lock = tray_menu.addAction(_t("Travar overlay"))
    action_lock.setCheckable(True)
    action_lock.setChecked(overlay.is_locked)

    def _on_lock_toggled(checked: bool) -> None:
        overlay.set_locked(checked)
        action_lock.setText(_t("Destravar overlay") if checked else _t("Travar overlay"))

    action_lock.triggered.connect(_on_lock_toggled)
    overlay.lock_toggled.connect(lambda locked: (
        action_lock.setChecked(locked),
        action_lock.setText(_t("Destravar overlay") if locked else _t("Travar overlay")),
    ))

    tray_menu.addSeparator()

    action_quit = tray_menu.addAction(_t("Sair"))

    def _quit() -> None:
        poller.stop()
        app.quit()

    action_quit.triggered.connect(_quit)

    tray_icon.setContextMenu(tray_menu)
    tray_icon.activated.connect(
        lambda reason: open_config()
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick
        else None
    )
    tray_icon.show()

    # notificações de desconexão
    def _on_device_disconnected(guid: str) -> None:
        tray_icon.showMessage(
            _t("Joystick desconectado"),
            _t("Dispositivo GUID {0}… foi desconectado.").format(guid[:8]),
            QSystemTrayIcon.MessageIcon.Warning,
            3000,
        )

    poller.device_disconnected.connect(_on_device_disconnected)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

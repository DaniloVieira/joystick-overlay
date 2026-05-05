from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional

from PySide6.QtCore import QPoint, Qt, Signal
from PySide6.QtGui import QAction, QColor, QCursor, QPainter
from PySide6.QtWidgets import QMenu, QWidget

from overlay.elements.base_element import OverlayElement
from platform_adapters.window_port import WindowPort
from state import AppState

if TYPE_CHECKING:
    from config import ConfigManager


class OverlayWindow(QWidget):
    """Janela transparente, frameless e always-on-top que renderiza os elementos.

    Dois modos:
    - Destravado: o usuário pode arrastar elementos. Cliques NÃO passam para o jogo.
    - Travado:    click-through ativo. Cliques passam para o jogo/janela abaixo.
    """

    open_config_requested = Signal()
    lock_toggled = Signal(bool)
    elements_changed = Signal()  # emitido quando elementos são adicionados/removidos

    def __init__(self, state: AppState, platform_adapter: WindowPort) -> None:
        super().__init__()
        self._state = state
        self._platform = platform_adapter
        self._elements: list[OverlayElement] = []
        self._locked: bool = False
        self._drag_element: Optional[OverlayElement] = None
        self._drag_offset: QPoint = QPoint()
        self._hover_element: Optional[OverlayElement] = None
        self._native_id: Optional[int] = None

        self._setup_window()

    # --- inicialização ---

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool  # sem entrada na barra de tarefas
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setMouseTracking(True)

        # cobre toda a tela principal
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen().geometry()
        self.setGeometry(screen)

    def init_platform(self) -> None:
        """Deve ser chamado após show() para obter o handle nativo."""
        self._native_id = self._platform.get_native_window_id(self)
        # aplica o estado inicial de click-through
        self._platform.set_click_through(self._native_id, self._locked)

    # --- carregamento de config ---

    def load_from_config(self, config_manager: "ConfigManager") -> None:
        self._config = config_manager
        self._locked = config_manager.locked
        self.setWindowOpacity(config_manager.opacity)
        self._elements = [
            OverlayElement.from_dict(d)
            for d in config_manager.data.get("elements", [])
        ]
        self.update()

    def add_element(self, element: OverlayElement) -> None:
        self._elements.append(element)
        self.elements_changed.emit()
        self.update()

    def remove_element(self, element_id: str) -> None:
        self._elements = [e for e in self._elements if e.id != element_id]
        self.elements_changed.emit()
        self.update()

    def refresh_element(self, element_dict: dict[str, Any]) -> None:
        for i, el in enumerate(self._elements):
            if el.id == element_dict["id"]:
                self._elements[i] = OverlayElement.from_dict(element_dict)
                break
        self.elements_changed.emit()
        self.update()

    # --- slot: atualiza overlay quando o poller emite dados ---

    def reload_elements(self, config_mgr: "ConfigManager") -> None:
        self._elements = [
            OverlayElement.from_dict(d)
            for d in config_mgr.data.get("elements", [])
        ]
        self.elements_changed.emit()
        self.update()

    def on_data_updated(self) -> None:
        self.update()

    # --- renderização ---

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        bg_alpha = self._config.bg_alpha if self._config else 255
        for element in self._elements:
            element.draw(painter, self._state, bg_alpha)

        # borda de seleção no modo destravado
        if not self._locked and self._hover_element is not None:
            rect = self._hover_element.bounding_rect()
            painter.setPen(QColor(255, 255, 255, 120))
            from PySide6.QtGui import QPen
            pen = QPen(QColor(255, 255, 255, 160), 1, Qt.DashLine)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawRect(rect)

        painter.end()

    # --- lock / unlock ---

    def set_locked(self, locked: bool) -> None:
        self._locked = locked
        if self._native_id is not None:
            self._platform.set_click_through(self._native_id, locked)
        if locked:
            self.setCursor(Qt.ArrowCursor)
        if hasattr(self, "_config"):
            self._config.locked = locked
        self.lock_toggled.emit(locked)
        self.update()

    def toggle_lock(self) -> None:
        self.set_locked(not self._locked)

    def toggle_visibility(self) -> None:
        self.setVisible(not self.isVisible())

    @property
    def is_locked(self) -> bool:
        return self._locked

    # --- eventos de mouse (apenas no modo destravado) ---

    def mousePressEvent(self, event) -> None:
        if self._locked:
            return
        if event.button() == Qt.LeftButton:
            pos = event.pos()
            for element in reversed(self._elements):
                if element.hit_test(pos.x(), pos.y()):
                    self._drag_element = element
                    self._drag_offset = pos - QPoint(element.x, element.y)
                    self.setCursor(Qt.ClosedHandCursor)
                    return

    def mouseMoveEvent(self, event) -> None:
        if self._locked:
            return
        pos = event.pos()
        if self._drag_element is not None:
            new_pos = pos - self._drag_offset
            self._drag_element.x = new_pos.x()
            self._drag_element.y = new_pos.y()
            self.update()
            return
        # atualiza hover
        hovered = None
        for element in reversed(self._elements):
            if element.hit_test(pos.x(), pos.y()):
                hovered = element
                break
        if hovered != self._hover_element:
            self._hover_element = hovered
            self.setCursor(Qt.SizeAllCursor if hovered else Qt.ArrowCursor)
            self.update()

    def mouseReleaseEvent(self, event) -> None:
        if self._locked:
            return
        if self._drag_element is not None and event.button() == Qt.LeftButton:
            # persiste nova posição
            if hasattr(self, "_config"):
                self._config.update_element_position(
                    self._drag_element.id,
                    self._drag_element.x,
                    self._drag_element.y,
                )
            self._drag_element = None
            self.setCursor(Qt.ArrowCursor)

    def contextMenuEvent(self, event) -> None:
        if self._locked:
            return
        pos = event.pos()
        target_element = None
        for element in reversed(self._elements):
            if element.hit_test(pos.x(), pos.y()):
                target_element = element
                break

        menu = QMenu(self)
        menu.setStyleSheet(
            "QMenu { background: #2b2b2b; color: #eee; border: 1px solid #555; }"
            "QMenu::item:selected { background: #444; }"
        )

        if target_element:
            action_edit = QAction(
                self.tr("Editar: {0}").format(target_element.summary()), self
            )
            action_edit.triggered.connect(
                lambda: self._request_edit_element(target_element)
            )
            action_remove = QAction(self.tr("Remover este elemento"), self)
            action_remove.triggered.connect(
                lambda: self._remove_element_confirmed(target_element)
            )
            menu.addAction(action_edit)
            menu.addAction(action_remove)
            menu.addSeparator()

        action_add = QAction(self.tr("Adicionar elemento…"), self)
        action_add.triggered.connect(self.open_config_requested)
        action_config = QAction(self.tr("Abrir configurações"), self)
        action_config.triggered.connect(self.open_config_requested)
        action_lock = QAction(self.tr("Travar overlay"), self)
        action_lock.triggered.connect(self.toggle_lock)

        menu.addAction(action_add)
        menu.addAction(action_config)
        menu.addSeparator()
        menu.addAction(action_lock)
        menu.exec(QCursor.pos())

    def _request_edit_element(self, element: OverlayElement) -> None:
        # A ConfigWindow escuta este sinal e abre o editor
        self.open_config_requested.emit()

    def _remove_element_confirmed(self, element: OverlayElement) -> None:
        self.remove_element(element.id)
        if hasattr(self, "_config"):
            self._config.remove_element(element.id)

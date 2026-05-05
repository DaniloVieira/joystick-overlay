from abc import ABC, abstractmethod


class WindowPort(ABC):
    """Port: contrato para operações de janela dependentes de plataforma."""

    @abstractmethod
    def get_native_window_id(self, widget) -> int:
        """Retorna o handle nativo da janela Qt (HWND no Windows, XID no X11).
        Deve ser chamado APÓS widget.show()."""

    @abstractmethod
    def set_click_through(self, window_id: int, enabled: bool) -> None:
        """Habilita ou desabilita a passagem de eventos de mouse para janelas abaixo."""

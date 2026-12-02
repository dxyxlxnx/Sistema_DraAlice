# main.py
import customtkinter as ctk

from config.settings import (
    APPEARANCE_MODE,
    APP_TITLE,
    WINDOW_MIN_HEIGHT,
    WINDOW_MIN_WIDTH,
    WINDOW_SIZE,
)
from config.theme import COLORS
from layouts import MainLayout
from views.auth_view import AuthView


class App(ctk.CTk):
    """Ventana principal que controla qué pantalla se muestra en cada momento."""

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode(APPEARANCE_MODE)
        self.title(APP_TITLE)
        self.geometry(WINDOW_SIZE)
        self.minsize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.configure(fg_color=COLORS["bg_body"])

        self.current_user = None
        self.current_view = None
        self.show_auth_view()

    def _swap_view(self, new_view):
        """Destruye la pantalla actual y monta la nueva ocupando toda la ventana."""
        if self.current_view is not None:
            self.current_view.destroy()
        self.current_view = new_view
        self.current_view.pack(fill="both", expand=True)

    def show_auth_view(self):
        self.current_user = None
        view = AuthView(master=self, on_auth_success=self.show_main_layout)
        self._swap_view(view)

    def show_main_layout(self, user: dict):
        self.current_user = user
        layout = MainLayout(
            master=self,
            user=user,
            on_logout=self.show_auth_view,
        )
        self._swap_view(layout)


if __name__ == "__main__":
    app = App()
    app.mainloop()

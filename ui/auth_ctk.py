"""
CustomTkinter authentication entry point.

UI lives in ui.auth; backend logic in ui.auth.service (JSON users unchanged).
"""

from ui.auth.auth_window import AuthWindow


def run_auth_app(initial_page: str = "login") -> None:
    """Launch auth UI. initial_page: 'login' or 'signup'."""
    AuthWindow(initial_page=initial_page)

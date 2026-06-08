"""Premium authentication UI package."""

__all__ = [
    "AuthWindow",
    "LeftBrandPanel",
    "LoginCard",
    "SignUpCard",
    "CustomInputField",
    "GradientButton",
    "GradientLabel",
    "GlassCard",
    "GoogleSignInButton",
]


def __getattr__(name: str):
    if name == "AuthWindow":
        from ui.auth.auth_window import AuthWindow

        return AuthWindow
    if name == "LeftBrandPanel":
        from ui.auth.left_brand_panel import LeftBrandPanel

        return LeftBrandPanel
    if name == "LoginCard":
        from ui.auth.login_card import LoginCard

        return LoginCard
    if name == "SignUpCard":
        from ui.auth.signup_card import SignUpCard

        return SignUpCard
    if name in ("CustomInputField", "GradientButton", "GradientLabel", "GlassCard", "GoogleSignInButton"):
        from ui.auth import components

        return getattr(components, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

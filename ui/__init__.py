"""CustomTkinter UI layer — presentation only."""

__all__ = ["ModernYogaApp"]


def __getattr__(name: str):
    if name == "ModernYogaApp":
        from ui.ctk_shell import ModernYogaApp

        return ModernYogaApp
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

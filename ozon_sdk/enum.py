"""Common string enum aliases and constants from the Go enum package."""
from .models import export_scalars

globals().update(export_scalars("enum"))
__all__ = [name for name in globals() if not name.startswith("_")]

"""Generated models for the returns API module."""
from .models import export_models as _export_models, export_scalars as _export_scalars
globals().update(_export_models("returns"))
globals().update(_export_scalars("returns"))
__all__ = [name for name in globals() if not name.startswith("_")]

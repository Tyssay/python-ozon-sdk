"""Generated models for the fbs API module."""
from .models import export_models as _export_models, export_scalars as _export_scalars
globals().update(_export_models("fbs"))
globals().update(_export_scalars("fbs"))
__all__ = [name for name in globals() if not name.startswith("_")]

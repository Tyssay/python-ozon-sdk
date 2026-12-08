"""Generated models for the prices API module."""
from .models import export_models as _export_models, export_scalars as _export_scalars
globals().update(_export_models("prices"))
globals().update(_export_scalars("prices"))
__all__ = [name for name in globals() if not name.startswith("_")]

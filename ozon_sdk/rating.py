"""Generated models for the rating API module."""
from .models import export_models as _export_models, export_scalars as _export_scalars
globals().update(_export_models("rating"))
globals().update(_export_scalars("rating"))
__all__ = [name for name in globals() if not name.startswith("_")]

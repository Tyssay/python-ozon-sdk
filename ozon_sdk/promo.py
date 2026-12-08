"""Generated models for the promo API module."""
from .models import export_models as _export_models, export_scalars as _export_scalars
globals().update(_export_models("promo"))
globals().update(_export_scalars("promo"))
__all__ = [name for name in globals() if not name.startswith("_")]

"""Generated endpoint and model metadata from the upstream Go SDK."""
import json
from pathlib import Path

_DATA = json.loads(Path(__file__).with_name("_metadata.json").read_text(encoding="utf-8"))
SERVICES = _DATA["services"]
METHODS = _DATA["methods"]
MODEL_FIELDS = _DATA["models"]
SCALAR_TYPES = _DATA.get("scalar_types", {})

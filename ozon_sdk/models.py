"""Generated, schema-aware model classes shared by all Ozon API modules."""
from __future__ import annotations

import re
from typing import Any

from ._metadata import MODEL_FIELDS, SCALAR_TYPES

def snake_case(name: str) -> str:
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()

_MODEL_CLASSES: dict[tuple[str, str], type] = {}

def _model_ref(module: str, name: str) -> type | None:
    if (module, name) in _MODEL_CLASSES:
        return _MODEL_CLASSES[(module, name)]
    return next((cls for (mod, n), cls in _MODEL_CLASSES.items() if n == name), None)

def _base_type(type_name: str) -> tuple[str, bool, bool]:
    value = type_name.strip()
    is_list = value.startswith("[]")
    if is_list:
        value = value[2:].strip()
    value = value.lstrip("*").strip()
    if value.startswith("map["):
        return "dict", is_list, True
    if value in ("interface{}", "any", "json.RawMessage"):
        return "any", is_list, False
    return value.rsplit(".", 1)[-1], is_list, False

def _zero(module: str, type_name: str, active: set[str] | None = None) -> Any:
    base, is_list, is_map = _base_type(type_name)
    if is_list or is_map:
        return None
    if base in ("string", "[]byte"):
        return ""
    if base == "bool":
        return False
    if base.startswith(("int", "uint", "float")):
        return 0
    scalar = SCALAR_TYPES.get(f"{module}.{base}") or SCALAR_TYPES.get(f"enum.{base}")
    if scalar:
        return {"string": "", "bool": False}.get(scalar["base"], 0)
    cls = _model_ref(module, base)
    if cls:
        active = active or set()
        key = f"{module}.{base}"
        if key in active:
            return None
        active.add(key)
        result = cls(_active=active)
        active.remove(key)
        return result
    return None

def _decode_value(module: str, type_name: str, value: Any) -> Any:
    if value is None:
        return None
    base, is_list, is_map = _base_type(type_name)
    if is_list:
        if not isinstance(value, list):
            raise ValueError(f"expected array for {type_name}")
        inner = type_name.strip()[2:].strip()
        return [_decode_value(module, inner, item) for item in value]
    if is_map:
        if not isinstance(value, dict):
            raise ValueError(f"expected object for {type_name}")
        inner = type_name.split("]", 1)[-1].strip()
        return {k: _decode_value(module, inner, v) for k, v in value.items()}
    cls = _model_ref(module, base)
    if cls and isinstance(value, (dict, str)):
        return cls.from_dict(value)
    if cls and not isinstance(value, dict):
        raise ValueError(f"expected object for {type_name}")
    scalar = SCALAR_TYPES.get(f"{module}.{base}") or SCALAR_TYPES.get(f"enum.{base}")
    primitive = scalar["base"] if scalar else base
    if primitive == "string" and not isinstance(value, str):
        raise ValueError(f"expected string for {type_name}")
    if primitive == "bool" and not isinstance(value, bool):
        raise ValueError(f"expected boolean for {type_name}")
    if primitive.startswith(("int", "uint", "float")) and (isinstance(value, bool) or not isinstance(value, (int, float))):
        raise ValueError(f"expected number for {type_name}")
    return value

def _to_json(value: Any) -> Any:
    if isinstance(value, Model):
        return value.to_dict()
    if isinstance(value, list):
        return [_to_json(item) for item in value]
    if isinstance(value, dict):
        return {k: _to_json(v) for k, v in value.items()}
    return value

class Model:
    """Base for generated models; accepts either JSON or Python field names."""
    __fields__: list[dict[str, Any]] = []
    __schema_module__: str = ""

    def __init__(self, _active: set[str] | None = None, **values: Any):
        by_name = {field["name"]: field for field in self.__fields__}
        by_go = {field["go_name"]: field for field in self.__fields__}
        by_json = {field["json"]: field for field in self.__fields__}
        for field in self.__fields__:
            key = field["name"]
            setattr(self, key, _zero(self.__schema_module__, field["type"], _active))
        for name, value in values.items():
            field = by_name.get(name) or by_go.get(name) or by_json.get(name)
            if not field:
                raise TypeError(f"{type(self).__name__} got an unexpected field {name!r}")
            setattr(self, field["name"], _decode_value(self.__schema_module__, field["type"], value))

    @classmethod
    def from_dict(cls, data: dict[str, Any]):
        if isinstance(data, str) and any(f["json"] == "url" for f in cls.__fields__):
            data = {"url": data}
        fields = {f["json"]: f for f in cls.__fields__}
        result = cls()
        for key, value in data.items():
            field = fields.get(key)
            if field:
                if value is None:
                    continue
                if ((cls.__name__ == "V4GetProductAttributesV4Response" and field["name"] == "total") or
                    (cls.__name__ == "V4GetProductAttributesV4ResponseResult" and field["name"] == "sku")) and isinstance(value, (int, float)) and not isinstance(value, bool):
                    value = str(value)
                setattr(result, field["name"], _decode_value(cls.__schema_module__, field["type"], value))
        return result

    def to_dict(self) -> dict[str, Any]:
        out = {}
        for field in self.__fields__:
            value = getattr(self, field["name"], None)
            if field["name"] == "last_changed_status_date" and isinstance(value, Model):
                if all(getattr(value, child["name"], None) in (None, "", 0, False) for child in value.__fields__):
                    continue
            if field["omitempty"] and (value is None or value is False or value == 0 or value == "" or value == [] or value == {}):
                continue
            out[field["json"]] = _to_json(value)
        return out

    def __repr__(self) -> str:
        values = ", ".join(f"{f['name']}={getattr(self, f['name'], None)!r}" for f in self.__fields__)
        return f"{type(self).__name__}({values})"

def _make_model(key: str, fields: list[dict[str, Any]]) -> type:
    module, name = key.split(".", 1)
    cls = type(name, (Model,), {
        "__module__": f"ozon_sdk.{module}",
        "__schema_module__": module,
        "__fields__": fields,
    })
    for field in fields:
        setattr(cls, field["go_name"], property(
            lambda self, n=field["name"]: getattr(self, n),
            lambda self, value, n=field["name"]: setattr(self, n, value),
        ))
    return cls

for _key, _fields in MODEL_FIELDS.items():
    _MODEL_CLASSES[tuple(_key.split(".", 1))] = _make_model(_key, _fields)

def model_class(module: str, name: str) -> type | None:
    return _model_ref(module, name)

def decode_response(module: str, name: str | None, value: Any) -> Any:
    if not name:
        return value
    cls = _model_ref(module, name)
    if value is None:
        return cls() if cls and cls.__fields__ else None
    if not isinstance(value, dict):
        raise ValueError(f"expected object for response {name}")
    if cls and not cls.__fields__:
        return value
    return cls.from_dict(value) if cls else value

def export_models(module: str) -> dict[str, type]:
    return {name: cls for (mod, name), cls in _MODEL_CLASSES.items() if mod == module}

def export_scalars(module: str) -> dict[str, Any]:
    exported = {}
    for key, definition in SCALAR_TYPES.items():
        mod, name = key.split(".", 1)
        if mod != module:
            continue
        enum_type = type(name, (str,), {"__module__": f"ozon_sdk.{module}"})
        for constant, value in definition["constants"].items():
            setattr(enum_type, constant, enum_type(value))
            exported[constant] = enum_type(value)
            short = constant
            if short.startswith(name):
                short = short[len(name):]
            short = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", short).strip("_").upper()
            if short:
                setattr(enum_type, short, enum_type(value))
        exported[name] = enum_type
    return exported

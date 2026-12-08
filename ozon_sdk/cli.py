"""JSON command line interface compatible with the upstream ozon command."""
from __future__ import annotations

import argparse
import base64
import getpass
import hashlib
import json
import os
import platform
import re
import stat
import subprocess
import sys
from pathlib import Path

from ._metadata import METHODS, MODEL_FIELDS, SCALAR_TYPES, SERVICES
from .client import Client
from .transport import APIError, ClientOptions, Language

MAX_VAULT_BYTES = 1 << 20
AAD = b"ozon-cli-vault-v1"

def config_path(override: str = "") -> Path:
    if override:
        return Path(override).expanduser()
    if os.getenv("OZON_CONFIG"):
        return Path(os.environ["OZON_CONFIG"]).expanduser()
    if os.name == "nt":
        root = Path(os.getenv("APPDATA") or Path.home() / "AppData/Roaming")
    elif platform.system() == "Darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path(os.getenv("XDG_CONFIG_HOME") or Path.home() / ".config")
    return root / "ozon" / "config.json"

def _machine_id() -> str:
    if os.name == "nt":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Cryptography") as key:
            return str(winreg.QueryValueEx(key, "MachineGuid")[0])
    if platform.system() == "Darwin":
        output = subprocess.check_output(["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"], text=True)
        match = re.search(r'"IOPlatformUUID"\s*=\s*"([^"]+)"', output)
        if match:
            return match.group(1)
        raise RuntimeError("cannot determine a stable machine identity on this system")
    for candidate in (Path("/etc/machine-id"), Path("/var/lib/dbus/machine-id")):
        try:
            value = candidate.read_text(encoding="utf-8").strip()
            if value:
                return value
        except OSError:
            continue
    raise RuntimeError("cannot determine a stable machine identity on this system")

def _machine_key() -> bytes:
    if os.name == "nt":
        try:
            import win32security
            user_id = win32security.LookupAccountName(None, getpass.getuser())[0]
        except ImportError:
            script = "[System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value"
            user_id = subprocess.check_output(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], text=True).strip()
    else:
        user_id = str(os.getuid()) if hasattr(os, "getuid") else getpass.getuser()
    material = f"go-ozon-sdk/profile-vault/v1\0{_machine_id()}\0{user_id}".encode()
    return hashlib.sha256(material).digest()

def _aesgcm():
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc:
        raise RuntimeError("encrypted profiles require the 'cryptography' package; install ozon-seller-sdk[cli]") from exc
    return AESGCM

def load_vault(path: Path) -> dict:
    data = path.read_bytes()
    if len(data) > MAX_VAULT_BYTES:
        raise ValueError("profile vault exceeds 1 MiB")
    if os.name != "nt" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise ValueError(f"profile vault {path} is readable by others; run chmod 600 on it")
    envelope = json.loads(data)
    if "profiles" in envelope:
        raise ValueError("profile file is not encrypted")
    if envelope.get("version") != 1:
        raise ValueError(f"unsupported profile vault version {envelope.get('version')}")
    try:
        nonce = base64.b64decode(envelope["nonce"], validate=True)
        ciphertext = base64.b64decode(envelope["ciphertext"], validate=True)
        if len(nonce) != 12:
            raise ValueError
        plaintext = _aesgcm()(_machine_key()).decrypt(nonce, ciphertext, AAD)
        config = json.loads(plaintext)
    except Exception as exc:
        raise ValueError("profile vault cannot be decrypted on this machine and user, or is corrupted") from exc
    if not isinstance(config.get("profiles"), dict):
        raise ValueError("invalid decrypted profile list")
    return config

def save_vault(path: Path, config: dict) -> None:
    import secrets
    path.parent.mkdir(parents=True, exist_ok=True)
    nonce = secrets.token_bytes(12)
    ciphertext = _aesgcm()(_machine_key()).encrypt(nonce, json.dumps(config, separators=(",", ":")).encode(), AAD)
    data = json.dumps({"version": 1, "nonce": base64.b64encode(nonce).decode(), "ciphertext": base64.b64encode(ciphertext).decode()}, indent=2).encode()
    temp = path.with_name(f".{path.name}.{secrets.token_hex(8)}.tmp")
    try:
        with temp.open("xb") as file:
            if os.name != "nt":
                os.chmod(temp, 0o600)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.replace(temp, path)
        if os.name != "nt":
            os.chmod(path, 0o600)
    finally:
        try:
            temp.unlink()
        except FileNotFoundError:
            pass

def _credentials(profile: str, config: str = "") -> tuple[str, str]:
    if not profile:
        client_id, api_key = os.getenv("OZON_CLIENT_ID", ""), os.getenv("OZON_API_KEY", "")
        if not client_id or not api_key:
            raise ValueError("OZON_CLIENT_ID and OZON_API_KEY must be set, or select --profile")
        return client_id, api_key
    profiles = load_vault(config_path(config))["profiles"]
    if profile not in profiles:
        raise ValueError(f"unknown profile {profile!r} (use ozon profile list)")
    item = profiles[profile]
    if not item.get("client_id") or not item.get("api_key"):
        raise ValueError(f"profile {profile!r} needs client_id and api_key")
    return item["client_id"], item["api_key"]

def _validate_request_type(module: str, type_name: str, value, location: str = "request") -> None:
    if value is None:
        return
    type_name = type_name.strip()
    is_list = type_name.startswith("[]")
    if is_list:
        if not isinstance(value, list):
            raise ValueError(f"decode request: {location} must be an array")
        inner = type_name[2:].strip().lstrip("*")
        for index, item in enumerate(value):
            _validate_request_type(module, inner, item, f"{location}[{index}]")
        return
    if type_name.startswith("map["):
        if not isinstance(value, dict):
            raise ValueError(f"decode request: {location} must be an object")
        inner = type_name.split("]", 1)[-1].strip()
        for key, item in value.items():
            _validate_request_type(module, inner, item, f"{location}.{key}")
        return
    type_name = type_name.lstrip("*")
    base = type_name.rsplit(".", 1)[-1]
    fields = MODEL_FIELDS.get(f"{module}.{base}")
    if fields:
        if not isinstance(value, dict):
            raise ValueError(f"decode request: {location} must be an object")
        by_json = {field["json"]: field for field in fields}
        unknown = sorted(set(value) - set(by_json))
        if unknown:
            raise ValueError(f"decode request: unknown field {unknown[0]!r} in {location}")
        for key, item in value.items():
            _validate_request_type(module, by_json[key]["type"], item, f"{location}.{key}")
        return
    if not fields and f"{module}.{base}" in MODEL_FIELDS:
        return  # Empty interface aliases accept arbitrary JSON values.
    scalar = SCALAR_TYPES.get(f"{module}.{base}") or SCALAR_TYPES.get(f"enum.{base}")
    primitive = scalar["base"] if scalar else base
    if primitive == "string" and not isinstance(value, str):
        raise ValueError(f"decode request: {location} must be a string")
    if primitive == "bool" and not isinstance(value, bool):
        raise ValueError(f"decode request: {location} must be a boolean")
    if primitive.startswith(("int", "uint", "float")) and (isinstance(value, bool) or not isinstance(value, (int, float))):
        raise ValueError(f"decode request: {location} must be a number")

def _methods(service: str | None = None):
    return sorted((m for m in METHODS if service is None or m["service"].lower() == service.lower()), key=lambda m: (m["service"], m["name"]))

def _service_name(value: str) -> str:
    match = next((name for name in SERVICES if name.lower() == value.lower()), None)
    if not match:
        raise ValueError(f"unknown service {value!r} (use ozon list)")
    return match

def _service_title(name: str) -> str:
    return {"fbo": "FBO", "fbs": "FBS"}.get(name, name.capitalize())

def _list(service: str | None):
    selected = _service_name(service) if service else None
    lines = []
    for method in _methods(selected):
        line = f"{_service_title(method['service'])}.{method['name']}"
        if method["request"]:
            line += f" *{method['request']}"
        lines.append(line)
    return "\n".join(lines)

def _profile(args):
    parser = argparse.ArgumentParser(prog=f"ozon profile {args.command}")
    parser.add_argument("--config", default="")
    if args.command in ("add", "set"):
        parser.add_argument("--client-id", default="")
        parser.add_argument("--api-key-env", default="")
    if args.command in ("add", "set", "remove"):
        parser.add_argument("name")
    opts = parser.parse_args(args.rest)
    path = config_path(opts.config)
    if path.exists():
        config = load_vault(path)
    elif args.command in ("add", "set"):
        config = {"profiles": {}}
    else:
        raise ValueError(f"profile vault {path} does not exist")
    profiles = config["profiles"]
    if args.command == "list":
        return "\n".join(sorted(profiles))
    name = opts.name
    if not name:
        raise ValueError("profile name cannot be empty")
    if args.command == "remove":
        if name not in profiles:
            raise ValueError(f"unknown profile {name!r}")
        del profiles[name]
    else:
        if args.command == "add" and name in profiles:
            raise ValueError(f"profile {name!r} already exists; use ozon profile set")
        client_id = opts.client_id or getpass.getpass("Client ID: ")
        api_key = os.getenv(opts.api_key_env, "") if opts.api_key_env else getpass.getpass("API Key: ")
        if not client_id or not api_key:
            raise ValueError("client ID and API key are required")
        profiles[name] = {"client_id": client_id, "api_key": api_key}
    save_vault(path, config)
    return f"Profile {'removed' if args.command == 'remove' else 'saved'}: {name}"

def _call(args):
    parser = argparse.ArgumentParser(prog="ozon call")
    parser.add_argument("--input", default="")
    parser.add_argument("--data", default="")
    parser.add_argument("--profile", default=os.getenv("OZON_PROFILE", ""))
    parser.add_argument("--config", default="")
    parser.add_argument("--language", default="")
    parser.add_argument("--timeout", type=_parse_timeout, default=30.0)
    parser.add_argument("--base-url", default="")
    parser.add_argument("service")
    parser.add_argument("method")
    opts = parser.parse_args(args)
    service = _service_name(opts.service)
    item = next((m for m in METHODS if m["service"] == service and m["name"] == opts.method), None)
    if not item:
        raise ValueError(f"unknown method {_service_title(service)}.{opts.method} (use ozon list {service})")
    if item["request"]:
        if not opts.input and not opts.data:
            raise ValueError(f"{_service_title(service)}.{opts.method} requires --input or --data")
        raw = opts.data if opts.data else (sys.stdin.read() if opts.input == "-" else Path(opts.input).read_text(encoding="utf-8"))
        body = json.loads(raw)
        if not isinstance(body, dict):
            raise ValueError("request must be a JSON object")
        declared = MODEL_FIELDS.get(f"{service}.{item['request']}")
        if declared:
            _validate_request_type(service, item["request"], body)
    else:
        if opts.input or opts.data:
            raise ValueError(f"{_service_title(service)}.{opts.method} does not accept a request body")
        body = None
    lang = {"": Language.DEFAULT, "default": Language.DEFAULT, "ru": Language.RU, "en": Language.EN, "tr": Language.TR, "zh-hans": Language.ZH_HANS}.get(opts.language.lower())
    if lang is None:
        raise ValueError(f"unsupported language {opts.language!r}")
    client_id, api_key = _credentials(opts.profile, opts.config)
    client = Client(client_id, api_key, ClientOptions(base_url=opts.base_url, timeout=opts.timeout, language=lang))
    result = getattr(getattr(client, service), item["name"])(body)
    return json.dumps({"ok": True} if not item["response"] else (result.to_dict() if hasattr(result, "to_dict") else result), ensure_ascii=False, indent=2)

def _parse_timeout(value: str) -> float:
    match = re.fullmatch(r"([0-9]+(?:\.[0-9]+)?)(ns|us|µs|ms|s|m|h)?", value.strip())
    if not match:
        raise argparse.ArgumentTypeError("timeout must be a number or Go-style duration such as 10s")
    amount = float(match.group(1))
    unit = match.group(2) or "s"
    return amount * {"ns": 1e-9, "us": 1e-6, "µs": 1e-6, "ms": 1e-3, "s": 1, "m": 60, "h": 3600}[unit]

def run(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if not argv or argv[0] in ("help", "-h", "--help"):
            print("Usage:\n  ozon list [service]\n  ozon config-path\n  ozon profile add|set|list|remove [flags] [name]\n  ozon profiles [--config FILE]\n  ozon call [flags] <service> <method>")
            return 0
        command, rest = argv[0], argv[1:]
        if command == "list":
            if len(rest) > 1:
                raise ValueError("usage: ozon list [service]")
            result = _list(rest[0] if rest else None)
        elif command == "config-path":
            result = str(config_path())
        elif command == "profiles":
            result = _profile(type("Args", (), {"command": "list", "rest": rest})())
        elif command == "profile":
            if not rest or rest[0] not in ("add", "set", "list", "remove"):
                raise ValueError("usage: ozon profile add|set|list|remove [flags] [name]")
            result = _profile(type("Args", (), {"command": rest[0], "rest": rest[1:]})())
        elif command == "call":
            result = _call(rest)
        else:
            raise ValueError(f"unknown command {command!r} (use ozon help)")
        if result:
            print(result)
        return 0
    except (ValueError, OSError, RuntimeError, APIError, argparse.ArgumentError) as exc:
        print(f"ozon: {exc}", file=sys.stderr)
        return 1

def main():
    raise SystemExit(run())

"""Service client assembled from the upstream SDK's public method catalogue."""
from __future__ import annotations

import re
from typing import Any

from ._metadata import METHODS, SERVICES
from .models import decode_response
from .transport import Client as TransportClient, ClientOptions, Language, OzonTransportError

def _snake(name: str) -> str:
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()

class LanguageContext:
    def __init__(self, language):
        self.language = language

def WithLanguage(context: Any, language: Language):
    """Return an immutable language context accepted by service calls."""
    return LanguageContext(language)

with_language = WithLanguage

class Service:
    def __init__(self, client: TransportClient, name: str):
        self._client, self.name = client, name
        for method in METHODS:
            if method["service"] == name:
                bound = _make_method(method).__get__(self, Service)
                setattr(self, method["name"], bound)
                setattr(self, _snake(method["name"]), bound)

    def __dir__(self):
        return sorted(set(super().__dir__()) | {m["name"] for m in METHODS if m["service"] == self.name} | {_snake(m["name"]) for m in METHODS if m["service"] == self.name})

def _make_method(meta):
    def invoke(self, request=None, *, language=None, context=None):
        if isinstance(context, LanguageContext):
            language = context.language
        body = request if meta["request"] else None
        if not meta["request"] and request is not None:
            raise TypeError(f"{meta['name']}() does not accept a request body")
        result = self._client.request(meta["method"], meta["path"], body, language=language)
        try:
            return decode_response(meta["service"], meta["response"], result)
        except (TypeError, ValueError) as exc:
            raise OzonTransportError(f"ozon: unmarshal response: {exc}") from exc
    invoke.__name__ = _snake(meta["name"])
    invoke.__qualname__ = f"Service.{invoke.__name__}"
    invoke.__doc__ = f"Call {meta['method']} {meta['path']} on the Ozon Seller API."
    return invoke

class Client:
    """Ozon Seller API client; service methods match the Go SDK names and paths."""
    def __init__(self, client_id: str, api_key: str, options: ClientOptions | dict | None = None):
        self._transport = TransportClient(client_id, api_key, options)
        for name in SERVICES:
            service = Service(self._transport, name)
            setattr(self, name, service)
            setattr(self, _service_title(name), service)

    @property
    def transport(self) -> TransportClient:
        return self._transport

def NewClient(client_id: str, api_key: str, options: ClientOptions | dict | None = None) -> Client:
    """Go-style constructor retained as a convenience alias."""
    return Client(client_id, api_key, options)

def _service_title(name: str) -> str:
    return {"fbo": "FBO", "fbs": "FBS"}.get(name, name.capitalize())

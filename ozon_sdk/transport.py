"""HTTP transport for the Ozon Seller API."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from enum import IntEnum
from typing import Any

DEFAULT_BASE_URL = "https://api-seller.ozon.ru"
DEFAULT_TIMEOUT = 30.0
DefaultBaseURL = DEFAULT_BASE_URL
DefaultTimeout = DEFAULT_TIMEOUT
DefaultMaxIdleConns = 20
DefaultMaxIdlePerHost = 10
DefaultIdleConnTimeout = 60.0
HeaderContentType = "application/json"
HeaderClientID = "Client-Id"
HeaderAPIKey = "Api-Key"
HeaderLanguage = "x-o3-language"

ErrCircleIsOpen = "Circle is open"
ErrInternal = "Internal error"
ErrInvalidAPIKey = "Invalid Api-Key"
ErrAPIKeyDeactivated = "Api-key is deactivated"
ErrMissingRole = "Api-Key is missing a required role"
ErrIPRestricted = "Api-Key is restricted to specific IP addresses"
ErrRateLimit = "You have reached request rate limit per second"
ErrPriceUpdateLimit = "error limiting: acquire limit per item"
ErrMethodNotAllowed = "method is not allowed"
ErrOfferNotFound = "offer_id_not_found"
ErrWarehouseNotFound = "WAREHOUSE_NOT_FOUND"
ErrProductNotCreated = "product_is_not_created"
ErrStockTooBig = "STOCK_TOO_BIG"
ErrNotFound = "NOT_FOUND_ERROR"
ErrTooManyRequests = "TOO_MANY_REQUESTS"
ErrInvalidCategoryPrice = "invalid_category_price"
ErrPriceNegative = "price_negative"
ErrSPUAlreadyExists = "SPU_already_exists"
ErrInvalidDensity = "Incorrect_density"
ErrMissingDimension = "missing_dimension"
ErrCategoryInvalid = "description_category_invalid"
ErrNameTooLong = "name_too_long"
ErrAllImageFailed = "all_image_failed"
ErrPriceOutOfRange = "price_out_of_range"
ErrPostingNotFound = "POSTING_NOT_FOUND"
ErrPostingAlreadyShip = "POSTING_ALREADY_SHIPPED"
ErrPostingAlreadyCancel = "POSTING_ALREADY_CANCELLED"
ErrIncorrectStatus = "HAS_INCORRECT_STATUS"
ErrTransitionNotPossible = "TRANSITION_IS_NOT_POSSIBLE"
ErrInvalidCancelReason = "HAS_INCORRECT_CANCEL_REASON"

class Language(IntEnum):
    DEFAULT = 0
    RU = 1
    EN = 2
    TR = 3
    ZH_HANS = 4

LanguageDefault = Language.DEFAULT
LanguageRU = Language.RU
LanguageEN = Language.EN
LanguageTR = Language.TR
LanguageZHHans = Language.ZH_HANS
_LANGUAGE_HEADERS = {Language.RU: "RU", Language.EN: "EN", Language.TR: "TR", Language.ZH_HANS: "zh-Hans"}

@dataclass
class ClientOptions:
    base_url: str = ""
    timeout: float = 0
    language: Language = Language.DEFAULT
    opener: Any = None
    BaseURL: str = ""
    Timeout: float = 0
    Language: Language | None = None
    HTTPClient: Any = None

class APIError(Exception):
    def __init__(self, status_code: int, code: int = 0, message: str = "", details: Any = None):
        self.status_code, self.code, self.message, self.details = status_code, code, message, details or []
        self.StatusCode, self.Code, self.Message, self.Details = status_code, code, message, self.details
        super().__init__(f"ozon API error (status={status_code}, code={code}): {message}" if message else f"ozon API error (status={status_code})")

class Client:
    def __init__(self, client_id: str, api_key: str, options: ClientOptions | dict | None = None):
        options = options or {}
        get = options.get if isinstance(options, dict) else lambda k, default=None: getattr(options, k, default)
        self.base_url = get("base_url", "") or get("BaseURL", "") or DEFAULT_BASE_URL
        timeout = get("timeout", 0) or get("Timeout", 0) or DEFAULT_TIMEOUT
        self.timeout = float(timeout.total_seconds() if hasattr(timeout, "total_seconds") else timeout)
        if self.timeout <= 0:
            self.timeout = DEFAULT_TIMEOUT
        lang = get("language", None)
        if lang is None:
            lang = get("Language", Language.DEFAULT)
        self.language = Language(lang)
        self.client_id, self.api_key = str(client_id), str(api_key)
        self.opener = get("opener", None) or get("HTTPClient", None) or urllib.request.build_opener()

    def request(self, method: str, path: str, body: Any = None, *, language: Language | int | str | None = None) -> Any:
        if language is None:
            selected = self.language
        elif isinstance(language, str):
            try:
                selected = {"RU": Language.RU, "EN": Language.EN, "TR": Language.TR, "zh-Hans": Language.ZH_HANS, "default": Language.DEFAULT}[language]
            except KeyError as exc:
                raise ValueError(f"ozon: unsupported response language {language!r}") from exc
        else:
            try:
                selected = Language(language)
            except ValueError as exc:
                raise ValueError(f"ozon: unsupported response language {language}") from exc
        url = self.base_url.rstrip("/") + "/" + path.lstrip("/")
        data = None if body is None else json.dumps(_jsonable(body), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        headers = {"Content-Type": "application/json", "Client-Id": self.client_id, "Api-Key": self.api_key}
        if selected != Language.DEFAULT:
            if selected not in _LANGUAGE_HEADERS:
                raise ValueError(f"ozon: unsupported response language {selected}")
            headers["x-o3-language"] = _LANGUAGE_HEADERS[selected]
        req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
        try:
            response = self.opener.open(req, timeout=self.timeout)
            status = getattr(response, "status", getattr(response, "code", 200))
            payload = response.read()
        except urllib.error.HTTPError as err:
            status, payload = err.code, err.read()
        except Exception as exc:
            raise OzonTransportError(f"ozon: do request: {exc}") from exc
        if status >= 400:
            try:
                content = json.loads(payload or b"{}")
            except (ValueError, TypeError):
                content = {}
            if not isinstance(content, dict):
                content = {}
            raise APIError(status, content.get("code", 0), content.get("message", ""), content.get("details"))
        if not payload:
            return None
        try:
            return json.loads(payload)
        except (ValueError, TypeError) as exc:
            raise OzonTransportError(f"ozon: unmarshal response: {exc}") from exc

    def post(self, path: str, body: Any = None, *, language=None):
        return self.request("POST", path, body, language=language)

    def get(self, path: str, body: Any = None, *, language=None):
        return self.request("GET", path, body, language=language)

    Post = post
    Get = get

class OzonTransportError(Exception):
    pass

def _jsonable(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    if isinstance(value, dict):
        return {k: _jsonable(v) for k, v in value.items()}
    return value

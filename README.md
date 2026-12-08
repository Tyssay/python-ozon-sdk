# Ozon Seller SDK for Python

Python port of [QuoVadis86/go-ozon-sdk](https://github.com/QuoVadis86/go-ozon-sdk). It includes all service methods from the upstream project, its request and response models, a JSON CLI, and support for encrypted credential profiles.

Project overview: open [web/index.html](web/index.html) in a browser.

## Install

```bash
python -m pip install .
```

Encrypted CLI profiles use AES-GCM. Install the optional dependency with `python -m pip install '.[cli]'`.

## Use the SDK

```python
from ozon_sdk import Client, ClientOptions, Language
from ozon_sdk.product import V3GetProductListRequest

client = Client("CLIENT_ID", "API_KEY", ClientOptions(language=Language.ZH_HANS))
response = client.product.GetProductList(V3GetProductListRequest(limit=10))
print(response)
```

Service methods are available in Go-style PascalCase and Python snake_case. Models accept snake_case attributes, Go-style field names, and JSON field names. Calls accept a model or a JSON-compatible dictionary. Per-call language can be passed as `language=Language.EN`.

The low-level transport is available at `client.transport`; `APIError` exposes `status_code`, `code`, `message`, and `details`.

## CLI

```bash
ozon list [service]
ozon call --data '{"limit":10,"filter":{}}' Product GetProductList
ozon profile add shop-a --client-id CLIENT_ID --api-key-env OZON_API_KEY
ozon profile list
ozon call --profile shop-a Seller SellerInfo
```

Without a profile, set `OZON_CLIENT_ID` and `OZON_API_KEY`. The CLI also accepts `--input FILE|-`, `--language RU|EN|TR|zh-Hans`, `--timeout SECONDS`, `--base-url URL`, and `--config FILE`.

## API coverage

The committed `ozon_sdk/_metadata.json` records all 278 public service methods and model fields extracted from the upstream Go SDK. The original OpenAPI document is included at `ozon_sdk/data/swagger.json`.

## Tests

```bash
python -m pytest
```

Tests use a local HTTP server; they do not call Ozon or require credentials.

## License

MIT. See [LICENSE](LICENSE).

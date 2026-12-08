<div align="center">
  <img src="web/py-ozon-wordmark.png" width="500" alt="py-ozon — Ozon Seller API for Python">
  <h1>Python SDK and CLI for the Ozon Seller API</h1>
  <p>A clean, practical toolkit for integrating Ozon Seller workflows into Python applications.</p>
</div>

---

<div align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10 and newer"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-547a37?style=flat-square" alt="MIT License"></a>
  <a href="web/api.html"><img src="https://img.shields.io/badge/API-278%20methods-788b45?style=flat-square" alt="278 API methods"></a>
  <br><br>
  <a href="README_CN.md">简体中文</a> ·
  <a href="web/index.html">Project overview</a> ·
  <a href="web/api.html">API reference</a> ·
  <a href="LICENSE">MIT License</a>
</div>

---

## Overview

`ozon-sdk` provides Python access to the Ozon Seller API. Its bundled catalog contains 20 services and 278 public methods, together with request and response models. Use the SDK in Python applications or make requests from the command line.

Browse the [API reference](web/api.html) to search methods, models, fields, and enums by service. The catalog is maintained in this repository; API behavior is ultimately determined by Ozon.

## Highlights

- **Pythonic service methods** with `snake_case` names and PascalCase compatibility aliases.
- **Flexible requests** that accept SDK models or JSON-compatible dictionaries.
- **Convenient model fields** that support Python, Go, and JSON naming conventions.
- **Standard-library runtime** for the SDK core.
- **Configurable transport** for API URL, timeout, language, and structured errors.
- **Practical CLI** for method discovery, JSON requests, stdin, and encrypted credential profiles.

## Installation

From the project directory:

```bash
python -m pip install .
```

Install the optional dependency for encrypted CLI profiles:

```bash
python -m pip install '.[cli]'
```

## Quick start

```python
from ozon_sdk import Client

client = Client("CLIENT_ID", "API_KEY")
response = client.product.get_product_list({
    "filter": {},
    "limit": 20,
})

for product in response.result.items:
    print(product.offer_id)
```

For typed requests and client configuration:

```python
from ozon_sdk import Client, ClientOptions, Language
from ozon_sdk.product import V3GetProductListRequest

client = Client(
    "CLIENT_ID",
    "API_KEY",
    ClientOptions(language=Language.ZH_HANS, timeout=30),
)
request = V3GetProductListRequest(limit=20)
response = client.product.GetProductList(request, language=Language.EN)
```

## Command line

Set credentials in the environment, then call an API method:

```bash
export OZON_CLIENT_ID="CLIENT_ID"
export OZON_API_KEY="API_KEY"

ozon list Product
ozon call --data '{"filter":{},"limit":20}' Product GetProductList
ozon call Seller SellerInfo
```

Use `ozon list` to inspect methods and request models. Request data can be passed with `--data JSON`, `--input FILE`, or `--input -`. Calls also accept `--profile`, `--config`, `--language`, `--timeout`, and `--base-url`; profiles are managed with `ozon profile add|set|list|remove`. See the [Chinese usage guide](README_CN.md) for configuration details.

Service methods support both `snake_case` and PascalCase names. Model fields accept Python, Go, and JSON names. Client options configure `base_url`, `timeout`, and the default response language; a per-call `language` overrides that default. HTTP errors raise `APIError` with `status_code`, `code`, `message`, and `details`; transport or JSON decoding failures raise `OzonTransportError`.

## API reference and metadata

- [Browsable API reference](web/api.html) for methods, request and response models, fields, and enums.
- [`ozon_sdk/_metadata.json`](ozon_sdk/_metadata.json), the machine-readable API catalog.
- [`ozon_sdk/data/swagger.json`](ozon_sdk/data/swagger.json), the bundled OpenAPI snapshot.

The API reference is generated from the metadata catalog. Regenerate it after updating metadata:

```bash
python scripts/generate_api_docs.py
```

## Tests

```bash
python -m pip install '.[test]'
python -m pytest
```

Tests use a local mock HTTP server and do not contact Ozon or require live credentials.

## Project pages

Start a static server from the repository root:

```bash
python -m http.server 8000
```

Then open `http://localhost:8000/web/` for the project overview or `http://localhost:8000/web/api.html` for the API reference.

## License

Distributed under the [MIT License](LICENSE).

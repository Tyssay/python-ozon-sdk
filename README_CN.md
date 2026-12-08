<div align="center">
  <img src="web/py-ozon-wordmark.png" width="500" alt="py-ozon — Ozon Seller API Python SDK">
  <h1>Ozon Seller API 的 Python SDK 与 CLI</h1>
  <p>简洁、实用的开发工具，帮助你在 Python 项目中接入 Ozon Seller API。</p>
</div>

---

<div align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.10 及以上"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-547a37?style=flat-square" alt="MIT 许可证"></a>
  <a href="web/api.html"><img src="https://img.shields.io/badge/API-278%20methods-788b45?style=flat-square" alt="278 个 API 方法"></a>
  <br><br>
  <a href="README.md">English</a> ·
  <a href="web/index.html">项目介绍</a> ·
  <a href="web/api.html">API 参考</a> ·
  <a href="LICENSE">MIT 许可证</a>
</div>

---

## 项目概览

`ozon-sdk` 为 Ozon Seller API 提供 Python 调用入口，覆盖仓库内目录中的 20 个服务、278 个公开方法及其请求与响应模型。你可以在 Python 程序中使用 SDK，也可以通过命令行直接发起 API 请求。

接口目录、模型字段和枚举均可在 [可浏览的 API 参考页](web/api.html)中按服务检索。目录数据由本仓库维护，具体接口行为仍以 Ozon 当前 API 为准。

## 设计亮点

- **熟悉的 Python 接口**：服务方法支持 `snake_case`，同时保留 PascalCase 兼容名称。
- **灵活的数据模型**：请求可使用 SDK 模型或 JSON 兼容字典；模型字段支持 Python、Go 和 JSON 命名。
- **轻量运行时**：SDK 核心仅依赖 Python 标准库。
- **可控的请求行为**：统一配置超时、API 地址和响应语言，并提供结构化错误信息。
- **即用型命令行**：支持方法查询、JSON 请求、标准输入及加密凭据配置。

## 安装

在项目目录中执行：

```bash
python -m pip install .
```

CLI 的加密 profile 使用 AES-GCM，需要额外安装可选依赖：

```bash
python -m pip install '.[cli]'
```

## 快速开始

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

也可以使用请求模型和客户端选项：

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

服务方法同时支持 `snake_case` 和 PascalCase 名称；模型字段可使用 Python、Go 或 JSON 命名。客户端选项可设置 `base_url`、`timeout` 和默认响应语言，单次调用的 `language` 参数可覆盖默认值。HTTP 错误会抛出 `APIError`，包含 `status_code`、`code`、`message` 和 `details`；网络或 JSON 解码问题会抛出 `OzonTransportError`。

## 命令行

设置 API 凭据环境变量后即可调用：

```bash
export OZON_CLIENT_ID="CLIENT_ID"
export OZON_API_KEY="API_KEY"

ozon list Product
ozon call --data '{"filter":{},"limit":20}' Product GetProductList
ozon call Seller SellerInfo
```

`ozon list` 可查看服务方法及请求模型。CLI 支持 `--profile NAME`、`--config FILE`、`--language RU|EN|TR|zh-Hans`、`--timeout SECONDS` 和 `--base-url URL`。请求体也可通过 `--input FILE` 或 `--input -` 传入。Profile 可用 `ozon profile add|set|list|remove` 管理；加密数据依赖当前设备和用户派生密钥，适合本机使用，不适合作为跨设备同步的凭据库。

## API 参考与元数据

- [服务与模型 API 参考](web/api.html)：按服务浏览方法、请求和响应模型、字段及枚举。
- [`ozon_sdk/_metadata.json`](ozon_sdk/_metadata.json)：供工具使用的机器可读 API 目录。
- [`ozon_sdk/data/swagger.json`](ozon_sdk/data/swagger.json)：随包提供的 OpenAPI 快照。

API 参考页根据元数据生成。更新元数据后运行：

```bash
python scripts/generate_api_docs.py
```

## 测试

```bash
python -m pip install '.[test]'
python -m pytest
```

测试通过本地模拟 HTTP 服务验证请求、响应解析和 CLI，不会连接 Ozon，也不需要真实凭据。

## 项目页面

在仓库根目录启动静态服务器：

```bash
python -m http.server 8000
```

然后访问 `http://localhost:8000/web/` 查看项目介绍，或打开 `http://localhost:8000/web/api.html` 浏览 API 参考。

## 许可证

本项目采用 [MIT License](LICENSE)。

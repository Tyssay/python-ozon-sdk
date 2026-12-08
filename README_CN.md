# Ozon Seller API Python SDK

本项目将 [QuoVadis86/go-ozon-sdk](https://github.com/QuoVadis86/go-ozon-sdk) 的卖家 API 客户端移植为 Python 包。当前接口目录包含 20 个服务、278 个方法及对应的数据模型。项目还提供 JSON CLI，方便在终端或脚本中调用接口。

项目介绍页位于 [web/index.html](web/index.html)，可浏览的接口参考见 [web/api.html](web/api.html)。接口与字段以包内模型和 [OpenAPI 快照](ozon_sdk/data/swagger.json) 为参考；Ozon API 可能独立于快照变化。建议在仓库根目录启动本地静态服务器后访问网页：

```bash
python -m http.server 8000
```

然后打开 `http://localhost:8000/web/`。API 参考页由 `ozon_sdk/_metadata.json` 生成；元数据更新后运行 `python scripts/generate_api_docs.py` 重新生成。

## 安装

在仓库根目录安装：

```bash
python -m pip install .
```

Python SDK 运行时只使用标准库。CLI 的加密 profile 需要额外安装 `cryptography`：

```bash
python -m pip install '.[cli]'
```

## SDK 用法

创建客户端并读取商品列表：

```python
from ozon_sdk import Client

client = Client("CLIENT_ID", "API_KEY")
response = client.product.get_product_list({
    "filter": {},
    "limit": 20,
})

for item in response.result.items:
    print(item.offer_id)
```

也可以创建模型对象作为请求参数：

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

服务方法既支持 Python 的 snake_case，也保留 Go SDK 的 PascalCase 名称。模型字段可用 Python 字段名、Go 字段名或 JSON 字段名赋值。客户端选项可设置 `base_url`、`timeout` 和默认响应语言；单次调用的 `language` 参数会覆盖默认语言。

HTTP 状态码为错误时会抛出 `APIError`，可读取 `status_code`、`code`、`message` 和 `details`。网络或 JSON 解码问题会抛出 `OzonTransportError`。

## CLI

设置环境变量后可以直接调用 SDK 方法：

```bash
export OZON_CLIENT_ID="CLIENT_ID"
export OZON_API_KEY="API_KEY"

ozon list Product
ozon call --data '{"filter":{},"limit":20}' Product GetProductList
ozon call Seller SellerInfo
```

`ozon list` 列出方法名和请求模型。需要请求体的方法使用 `--data JSON`、`--input FILE` 或 `--input -`；响应以 JSON 写到标准输出，错误信息写到标准错误。

CLI 支持 `--profile NAME`、`--language RU|EN|TR|zh-Hans`、`--timeout 10s`、`--base-url URL` 和 `--config FILE`。profile 可通过 `ozon profile add|set|list|remove` 管理。加密 profile 使用 AES-GCM，密钥根据当前机器和用户派生，不能作为跨设备同步的凭据库。

## 接口覆盖

服务对象包括 Product、FBO、FBS、Promo、Warehouse、Review、Returns、Finance、Report、Category、Chat、Seller 等模块。可浏览的 [API 参考](web/api.html)列出方法路径、请求与响应模型、模型字段和枚举常量；机器可读清单见 [ozon_sdk/_metadata.json](ozon_sdk/_metadata.json)。SDK 保留上游的兼容方法；目录中的方法数不等同于 Ozon 当前在线接口数。

## 测试

```bash
python -m pip install '.[test]'
python -m pytest
```

测试通过本地模拟 HTTP 服务验证方法路由、请求头、模型解析和 CLI，不会访问 Ozon，也不需要真实凭据。

## 许可证

MIT，见 [LICENSE](LICENSE)。

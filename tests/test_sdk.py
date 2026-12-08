import json
from importlib.resources import files
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from ozon_sdk import APIError, Client, ClientOptions, Language, WithLanguage
from ozon_sdk._metadata import METHODS, MODEL_FIELDS
from ozon_sdk.models import Model
from ozon_sdk.product import GetProductAttributesResponseImage, V3GetProductListRequest

class Recorder(BaseHTTPRequestHandler):
    requests = []
    response = {"result": {"items": []}}
    status = 200

    def _record(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = self.rfile.read(length) if length else b""
        type(self).requests.append((self.command, self.path, dict(self.headers), payload))
        self.send_response(type(self).status)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps(type(self).response).encode())

    def do_POST(self):
        self._record()

    def do_GET(self):
        self._record()

    def log_message(self, *_):
        pass

@pytest.fixture
def server():
    Recorder.requests = []
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Recorder)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()
    thread.join()

def test_every_upstream_method_is_exposed():
    client = Client("id", "key", ClientOptions(base_url="http://localhost"))
    assert len(METHODS) == 278
    for method in METHODS:
        service = getattr(client, method["service"])
        assert callable(getattr(service, method["name"]))
        assert callable(getattr(service, _snake(method["name"])))

def test_upstream_openapi_snapshot_is_bundled():
    spec = files("ozon_sdk.data").joinpath("swagger.json")
    document = json.loads(spec.read_text(encoding="utf-8"))
    assert document["openapi"].startswith("3.")
    assert "paths" in document

def test_every_upstream_method_calls_its_recorded_endpoint(server):
    client = Client("id", "key", ClientOptions(base_url=server))
    Recorder.response = {}
    for meta in METHODS:
        service = getattr(client, meta["service"])
        args = ({},) if meta["request"] else ()
        getattr(service, meta["name"])(*args)
    assert len(Recorder.requests) == len(METHODS)
    for index, (received, meta) in enumerate(zip(Recorder.requests, METHODS)):
        assert received[0] == meta["method"].upper()
        assert received[1] == meta["path"], f"request {index} was {received[1]}, expected {meta['path']} ({meta['service']}.{meta['name']})"

def _snake(name):
    import re
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name).lower()

def test_request_headers_body_and_response_model(server):
    Recorder.response = {"items": [{"offer_id": "sku-1", "id": 42}]}
    client = Client("client-id", "api-key", ClientOptions(base_url=server, language=Language.EN))
    response = client.product.get_product_info_list({"filter": {}, "limit": 10})
    method, path, headers, body = Recorder.requests[-1]
    assert (method, path) == ("POST", "/v3/product/info/list")
    assert headers["Client-Id"] == "client-id"
    assert headers["Api-Key"] == "api-key"
    assert headers["X-O3-Language"] == "EN"
    assert json.loads(body) == {"filter": {}, "limit": 10}
    assert isinstance(response, Model)
    assert response.items[0].offer_id == "sku-1"
    assert response.items[0].id == 42

def test_language_override_is_per_call(server):
    client = Client("id", "key", ClientOptions(base_url=server, language=Language.RU))
    client.seller.SellerInfo()
    assert Recorder.requests[-1][2]["X-O3-Language"] == "RU"
    client.seller.SellerInfo(language=Language.ZH_HANS)
    assert Recorder.requests[-1][2]["X-O3-Language"] == "zh-Hans"
    client.seller.SellerInfo(context=WithLanguage(None, Language.DEFAULT))
    assert "X-O3-Language" not in Recorder.requests[-1][2]

def test_no_body_endpoint_does_not_send_body(server):
    client = Client("id", "key", ClientOptions(base_url=server))
    client.seller.SellerInfo()
    assert Recorder.requests[-1][3] == b""

def test_http_error_becomes_api_error(server):
    Recorder.status = 403
    Recorder.response = {"code": 7, "message": "invalid key", "details": []}
    try:
        with pytest.raises(APIError) as caught:
            Client("id", "key", ClientOptions(base_url=server)).seller.SellerInfo()
        assert caught.value.status_code == 403
        assert caught.value.code == 7
        assert caught.value.message == "invalid key"
    finally:
        Recorder.status = 200
        Recorder.response = {"result": {"items": []}}

def test_models_cover_every_method_type_and_serialize_go_fields():
    known = set(MODEL_FIELDS)
    assert all(not m[key] or f"{m['service']}.{m[key]}" in known for m in METHODS for key in ("request", "response"))
    request = V3GetProductListRequest(Limit=4, Filter={"offer_id": ["x"]})
    assert request.limit == 4
    assert request.to_dict()["limit"] == 4
    assert request.to_dict()["filter"]["offer_id"] == ["x"]
    assert GetProductAttributesResponseImage.from_dict("https://img.example/x.jpg").url == "https://img.example/x.jpg"
    from ozon_sdk.seller import CompanyTaxSystem, CompanyTaxSystemOsno, InfoResponseCompany
    assert CompanyTaxSystem.OSNO == CompanyTaxSystemOsno == "OSNO"
    assert InfoResponseCompany().to_dict()["currency"] == ""

def test_go_service_field_aliases_keep_initialisms():
    client = Client("id", "key")
    assert client.FBO is client.fbo
    assert client.FBS is client.fbs

def test_v4_numeric_string_union_and_filter_compatibility():
    from ozon_sdk.models import decode_response
    response = decode_response("product", "V4GetProductAttributesV4Response", {"total": 2, "result": [{"sku": 123, "images": ["https://img/x"]}]})
    assert response.total == "2"
    assert response.result[0].sku == "123"
    assert response.result[0].images[0].url == "https://img/x"
    from ozon_sdk.fbs import PostingV4PostingFbsListRequestFilter
    assert "last_changed_status_date" not in PostingV4PostingFbsListRequestFilter().to_dict()

def test_cli_lists_and_calls_without_live_credentials(server, monkeypatch, capsys):
    from ozon_sdk.cli import run
    monkeypatch.setenv("OZON_CLIENT_ID", "client")
    monkeypatch.setenv("OZON_API_KEY", "key")
    assert run(["list", "Seller"]) == 0
    assert "Seller.SellerInfo" in capsys.readouterr().out
    Recorder.response = {"result": {"items": []}}
    assert run(["call", "--base-url", server, "--data", '{"limit":5}', "Product", "GetProductList"]) == 0
    assert json.loads(capsys.readouterr().out)["result"]["items"] == []
    assert json.loads(Recorder.requests[-1][3]) == {"limit": 5}

def test_cli_rejects_unknown_request_fields(monkeypatch, capsys):
    from ozon_sdk.cli import run
    monkeypatch.setenv("OZON_CLIENT_ID", "client")
    monkeypatch.setenv("OZON_API_KEY", "key")
    assert run(["call", "--data", '{"unknown":1}', "Product", "GetProductList"]) == 1
    assert "unknown field" in capsys.readouterr().err
    assert run(["call", "--data", '{"filter":{"unknown":1}}', "Product", "GetProductList"]) == 1
    assert "unknown field" in capsys.readouterr().err

def test_encrypted_profile_round_trip(tmp_path):
    pytest.importorskip("cryptography")
    from ozon_sdk.cli import load_vault, save_vault
    path = tmp_path / "config.json"
    expected = {"profiles": {"shop": {"client_id": "id", "api_key": "secret"}}}
    save_vault(path, expected)
    assert load_vault(path) == expected
    assert "secret" not in path.read_text(encoding="utf-8")

# SDK maintenance

## API source and generated catalogue

- Upstream OpenAPI snapshot: `ozon_sdk/data/swagger.json`
- Runtime endpoint and model catalogue: `ozon_sdk/_metadata.json`
- HTTP transport and errors: `ozon_sdk/transport.py`
- Generated model decoding: `ozon_sdk/models.py`
- Service wrappers: `ozon_sdk/client.py`

The endpoint catalogue preserves method names and routes from the Go SDK, including retired compatibility calls. Update it alongside the service model tests when refreshing the upstream project. Review removed and relocated operations before replacing the Swagger snapshot:

```bash
python scripts/swagger_diff.py OLD.json ozon_sdk/data/swagger.json
python -m pytest
```

Keep the custom product-attributes V4 decoding behavior: image entries can be URL strings or objects, and `sku` and `total` can be strings or JSON numbers. Keep the per-call language header override and legacy methods as well.

## Tests

The suite exercises every recorded method against a local HTTP server. No Ozon credentials or live API calls are required. Run it with:

```bash
python -m pytest
```

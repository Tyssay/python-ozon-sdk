#!/usr/bin/env python3
"""Generate the lightweight API reference page from SDK metadata."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
METADATA_PATH = ROOT / "ozon_sdk" / "_metadata.json"
OUTPUT_PATH = ROOT / "web" / "api.html"


def service_title(service: str) -> str:
    return service.upper() if service in {"fbo", "fbs"} else service.title()


def main() -> None:
    metadata = json.loads(METADATA_PATH.read_text(encoding="utf-8"))
    services = metadata["services"]
    methods = metadata["methods"]
    models = metadata["models"]
    enums = metadata.get("scalar_types", {})
    method_counts = {
        service: sum(method["service"] == service for method in methods)
        for service in services
    }
    model_counts = {
        service: sum(key.startswith(f"{service}.") for key in models)
        for service in services
    }
    service_nav = "".join(
        f'<button class="service-link{" is-active" if service == "product" else ""}" '
        f'data-service="{service}" aria-pressed="{"true" if service == "product" else "false"}">'
        f'<span>{service_title(service)}</span><small>{method_counts[service]}</small></button>'
        for service in services
    )
    model_nav = "".join(
        f'<button class="model-service-button{" is-active" if service == "product" else ""}" '
        f'data-service="{service}" aria-pressed="{"true" if service == "product" else "false"}">'
        f'{service_title(service)} <small>{model_counts[service]}</small></button>'
        for service in services
    )
    data = json.dumps(
        {"services": services, "methods": methods, "models": models, "enums": enums},
        ensure_ascii=False,
        separators=(",", ":"),
    ).replace("<", "\\u003c")
    html = f'''<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f7f8f6">
  <meta name="description" content="Ozon Seller API Python SDK 接口参考：服务、HTTP 路径、请求响应模型和字段定义。">
  <title>API 参考 — Ozon Seller SDK</title>
  <link rel="icon" href="./favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="./api.css">
  <script id="api-data" type="application/json">{data}</script>
  <script src="./api.js" defer></script>
</head>
<body class="api-page">
  <a class="skip-link" href="#main">跳转到正文</a>
  <header class="topbar">
    <a class="brand" href="./index.html" aria-label="回到 SDK 首页"><span class="brand-mark" aria-hidden="true"><span></span><span></span><span></span></span><span>seller<span class="brand-muted">.sdk</span></span><span class="brand-python">PYTHON</span></a>
    <nav class="nav-links api-top-nav" aria-label="文档导航"><a href="./index.html">SDK 介绍</a><a class="is-current" href="./api.html" aria-current="page">API 参考</a><a href="../README_CN.md">安装与用法</a></nav>
    <a class="top-cta" href="../README_CN.md">使用指南 <span aria-hidden="true">↗</span></a>
  </header>
  <div class="docs-shell" id="top">
    <aside class="docs-sidebar" aria-label="API 服务导航">
      <a class="sidebar-back" href="./index.html">← SDK 介绍页</a>
      <div class="sidebar-label">API SERVICES</div>
      <nav class="service-nav" aria-label="选择接口服务">{service_nav}</nav>
      <div class="sidebar-label model-nav-label">REFERENCE</div>
      <button class="model-nav-link" data-mode="model">数据模型与枚举</button>
      <div class="sidebar-foot">由 <code>_metadata.json</code><br>生成 · 接口目录快照</div>
    </aside>
    <main class="docs-main" id="main">
      <section class="docs-intro">
        <div class="breadcrumb"><a href="./index.html">SDK</a><span>/</span><span>API 参考</span></div>
        <span class="section-kicker">接口与模型目录</span>
        <h1>API 参考</h1>
        <p>按服务浏览 SDK 暴露的方法，查看 HTTP 路径以及对应的数据模型。目录也包含兼容方法；字段定义来自本项目模型，Ozon API 后续变更不一定同步到此快照。</p>
        <div class="docs-stats"><span><b>{len(services)}</b> 服务</span><span><b>{len(methods)}</b> 方法</span><span><b>{len(models)}</b> 模型</span><span><b>{len(enums)}</b> 枚举定义</span></div>
        <div class="docs-search-wrap"><label class="docs-search"><span aria-hidden="true">⌕</span><input id="docs-search" type="search" placeholder="搜索方法、路径、模型或字段…" autocomplete="off"><kbd>/</kbd></label><span id="search-count" class="search-count"></span></div>
        <div class="search-modes" role="group" aria-label="搜索范围"><button class="mode-button is-active" data-mode="all" aria-pressed="true">全部</button><button class="mode-button" data-mode="endpoint" aria-pressed="false">接口</button><button class="mode-button" data-mode="model" aria-pressed="false">模型</button></div>
      </section>
      <div id="no-results" class="no-results" hidden>没有找到匹配内容，请调整关键词。</div>
      <section id="endpoint-content" aria-live="polite">
        <div class="api-section-heading"><div><span class="section-kicker">当前服务</span><h2 id="service-title">Product</h2></div><span id="endpoint-total" class="group-count"></span></div>
        <div id="endpoint-list" class="endpoint-list"></div>
      </section>
      <section class="model-catalog" id="models" hidden>
        <div class="model-intro"><span class="section-kicker">字段定义</span><h2>数据模型</h2><p>查看 JSON 字段名、Python 属性名、类型及零值序列化规则。选择服务或直接搜索字段。</p></div>
        <div id="model-service-picker" class="model-service-picker">{model_nav}</div>
        <div id="model-results" class="model-list" aria-live="polite"></div>
        <button id="load-more" class="load-more" hidden>加载更多</button>
      </section>
      <footer class="docs-footer"><a href="./index.html">← SDK 介绍</a><span>API 数据来源：本仓库 <code>ozon_sdk/_metadata.json</code></span><a href="../README_CN.md">安装与调用指南 →</a></footer>
    </main>
  </div>
</body>
</html>
'''
    OUTPUT_PATH.write_text(html, encoding="utf-8")
    print(f"Generated {OUTPUT_PATH.relative_to(ROOT)} ({len(methods)} methods, {len(models)} models).")


if __name__ == "__main__":
    main()

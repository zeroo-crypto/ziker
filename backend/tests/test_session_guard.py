"""
B1 and KT4: only the page opened by this server can use the API
"""

import re

import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.tests.clients import BASE_URL, page_client

API_ROUTES = [
    (method.upper(), path)
    for path, methods in app.openapi()["paths"].items()
    if path.startswith("/api/")
    for method in methods
]


def stranger(**headers) -> TestClient:
    return TestClient(app, base_url=BASE_URL, headers=headers)


@pytest.mark.parametrize("method,path", API_ROUTES)
@pytest.mark.parametrize("headers", [{}, {"X-ZEROO-Token": ""}, {"X-ZEROO-Token": "salah"}, {"X-ZEROO-Token": "é"}])
def test_every_api_route_needs_the_token(method, path, headers):
    encoded = {name: value.encode("utf-8") for name, value in headers.items()}
    assert stranger(**encoded).request(method, path).status_code == 401


def test_route_list_is_complete():
    assert len(API_ROUTES) >= 23


def test_unknown_api_path_needs_the_token_too():
    assert stranger().get("/api/tidak-ada").status_code == 401


def test_page_carries_the_token_and_can_use_the_api():
    assert page_client(app).get("/api/system/health").status_code == 200


def test_token_is_only_on_the_page():
    page = stranger().get("/")
    token = re.search(r'<meta name="zeroo-token" content="([^"]{32,})">', page.text).group(1)
    assert "no-store" in page.headers["cache-control"]
    for path in ["/static/index.html", "/static/app.js", "/openapi.json", "/favicon.ico"]:
        assert token not in stranger().get(path).text


@pytest.mark.parametrize("host", ["evil.example", "evil.example:8765", "127.0.0.1.evil.example", "192.168.1.5:8765", ""])
def test_unknown_host_is_refused(host):
    client = page_client(app)
    for path in ["/", "/api/system/health", "/static/app.js"]:
        assert client.get(path, headers={"Host": host}).status_code == 403


@pytest.mark.parametrize("host", ["127.0.0.1:8765", "localhost:8765", "127.0.0.1:51234", "LOCALHOST:8765"])
def test_own_hosts_are_accepted(host):
    assert page_client(app).get("/api/system/health", headers={"Host": host}).status_code == 200


@pytest.mark.parametrize("origin", [
    "https://evil.example", "null", "http://localhost:3000", "http://127.0.0.1:5173", "https://127.0.0.1:8765",
])
def test_unknown_origin_is_refused_even_with_the_token(origin):
    client = page_client(app)
    refused = client.get("/api/system/health", headers={"Origin": origin})
    assert refused.status_code == 403
    assert "access-control-allow-origin" not in refused.headers
    preflight = client.options("/api/toolbox/merge", headers={
        "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-zeroo-token",
    })
    assert "access-control-allow-origin" not in preflight.headers


def test_own_origin_is_accepted():
    assert page_client(app).get("/api/system/health", headers={"Origin": BASE_URL}).status_code == 200


def test_refused_upload_is_not_stored(tmp_path):
    files = {"file": ("a.pdf", b"%PDF-1.7", "application/pdf")}
    assert stranger().post("/api/toolbox/compress", files=files).status_code == 401
    assert [p for p in tmp_path.rglob("*") if p.is_file()] == []

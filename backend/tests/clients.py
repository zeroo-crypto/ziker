"""
Test client that behaves like the page in a browser: opens "/" first, then sends the token it found there
"""

import re

from fastapi.testclient import TestClient

BASE_URL = "http://127.0.0.1:8765"


def page_client(asgi_app) -> TestClient:
    client = TestClient(asgi_app, base_url=BASE_URL)
    token = re.search(r'<meta name="zeroo-token" content="([^"]+)">', client.get("/").text)
    if token:
        client.headers["X-ZEROO-Token"] = token.group(1)
    return client

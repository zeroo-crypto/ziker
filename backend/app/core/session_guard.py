"""
ZEROo Local Document Agent — Session Guard (KT4, B1)

The server listens on 127.0.0.1, but any website open in the same browser can send requests there.
Three checks keep those requests out:
  Host   must be this device, so a domain that points to 127.0.0.1 cannot read the page.
  Origin must be the page of this server, when the browser sends one.
  Token  is made at every start and is only written into the page at "/". Every /api/* request needs it.
"""

import re
import secrets
from typing import Optional

from starlette.datastructures import Headers
from starlette.responses import JSONResponse

SESSION_TOKEN = secrets.token_urlsafe(32)
TOKEN_HEADER = "x-zeroo-token"
EMPTY_TOKEN_TAG = '<meta name="zeroo-token" content="">'
OWN_HOST = re.compile(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", re.IGNORECASE)


def page_with_token(html: str) -> str:
    return html.replace(EMPTY_TOKEN_TAG, EMPTY_TOKEN_TAG.replace('""', f'"{SESSION_TOKEN}"'), 1)


def refusal(scope) -> Optional[JSONResponse]:
    """The response for a request that may not continue, or None."""
    headers = Headers(scope=scope)
    host = headers.get("host", "")
    if not OWN_HOST.fullmatch(host):
        return JSONResponse({"error": "UNKNOWN_HOST", "detail": "Alamat server tidak dikenal."}, 403)

    origin = headers.get("origin")
    if origin is not None and origin.lower() != f"{scope['scheme']}://{host}".lower():
        return JSONResponse({"error": "UNKNOWN_ORIGIN", "detail": "Permintaan dari situs lain ditolak."}, 403)

    path = scope["path"]
    if path == "/api" or path.startswith("/api/"):
        token = headers.get(TOKEN_HEADER, "").encode("latin-1")
        if not secrets.compare_digest(token, SESSION_TOKEN.encode("ascii")):
            detail = "Sesi aplikasi sudah berganti. Muat ulang halaman ini, lalu coba lagi."
            return JSONResponse({"error": "SESSION_TOKEN_REQUIRED", "detail": detail}, 401)
    return None


class SessionGuard:
    """ASGI middleware that answers before the request body is read."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        refused = refusal(scope) if scope["type"] == "http" else None
        await (refused or self.app)(scope, receive, send)

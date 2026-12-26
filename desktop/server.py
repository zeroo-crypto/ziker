"""
ZEROo PDF Agent — Local server on a random port, and storage for finished results

The session token (KT4) is checked by backend.app.core.session_guard inside the wrapped application.
"""

import json
import shutil
import socket
import threading
import time
import uuid
from dataclasses import dataclass
from email.message import Message
from pathlib import Path
from typing import Dict, Optional

import uvicorn

HOST = "127.0.0.1"
START_TIMEOUT_SECONDS = 30


@dataclass
class Result:
    path: Path
    filename: str


class ResultStore:
    """Finished documents that wait for the user to choose where to save them."""

    def __init__(self, folder: Path):
        self._folder = folder / f"results_{uuid.uuid4().hex[:12]}"
        self._items: Dict[str, Result] = {}

    def new_file(self) -> Path:
        self._folder.mkdir(parents=True, exist_ok=True)
        return self._folder / uuid.uuid4().hex

    def add(self, path: Path, filename: str) -> str:
        result_id = uuid.uuid4().hex
        self._items[result_id] = Result(path, filename)
        return result_id

    def get(self, result_id: str) -> Optional[Result]:
        return self._items.get(result_id)

    def discard(self, result_id: str) -> None:
        result = self._items.pop(result_id, None)
        if result:
            result.path.unlink(missing_ok=True)

    def clear(self) -> None:
        self._items.clear()
        shutil.rmtree(self._folder, ignore_errors=True)


class HoldResults:
    """
    ASGI wrapper: when a request carries `X-ZEROO-App: 1`, a downloadable answer is kept in
    the ResultStore and replaced by JSON. Every other request passes through unchanged.
    """

    def __init__(self, app, results: ResultStore):
        self.app = app
        self.results = results

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or dict(scope["headers"]).get(b"x-zeroo-app") != b"1":
            await self.app(scope, receive, send)
            return

        held = None  # (open file, path, original headers) while a download is being kept

        async def hold(message):
            nonlocal held
            if message["type"] == "http.response.start":
                headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in message["headers"]}
                if message["status"] == 200 and headers.get("content-disposition", "").startswith("attachment"):
                    path = self.results.new_file()
                    held = (open(path, "wb"), path, headers)
                    return
            elif message["type"] == "http.response.body" and held:
                file, path, headers = held
                file.write(message.get("body", b""))
                if not message.get("more_body"):
                    file.close()
                    await self._send_summary(send, path, headers)
                return
            await send(message)

        try:
            await self.app(scope, receive, hold)
        finally:
            if held:
                held[0].close()

    async def _send_summary(self, send, path: Path, headers: Dict[str, str]) -> None:
        disposition = Message()
        disposition["content-disposition"] = headers["content-disposition"]
        filename = disposition.get_filename() or "hasil"
        metrics = {k: v for k, v in headers.items() if k.startswith("x-")}
        body = json.dumps({
            "result_id": self.results.add(path, filename),
            "filename": filename,
            "size_bytes": path.stat().st_size,
            "metrics": metrics,
        }).encode("utf-8")
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [
                (b"content-type", b"application/json"),
                (b"content-length", str(len(body)).encode()),
                *((k.encode("latin-1"), v.encode("latin-1")) for k, v in metrics.items()),
            ],
        })
        await send({"type": "http.response.body", "body": body})


class LocalServer:
    """Runs the FastAPI application in a thread, on a free port chosen by Windows."""

    def __init__(self, app):
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._socket.bind((HOST, 0))
        self.port = self._socket.getsockname()[1]
        # log_config=None: pythonw has no stdout, which the default configuration needs.
        config = uvicorn.Config(app, log_config=None, access_log=False)
        self._server = uvicorn.Server(config)
        self._thread = threading.Thread(target=self._server.run, kwargs={"sockets": [self._socket]}, daemon=True)

    @property
    def url(self) -> str:
        return f"http://{HOST}:{self.port}"

    def start(self) -> None:
        self._thread.start()
        deadline = time.monotonic() + START_TIMEOUT_SECONDS
        while not self._server.started:
            if not self._thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("Server lokal tidak bisa dimulai.")
            time.sleep(0.02)

    def stop(self) -> None:
        self._server.should_exit = True
        self._thread.join(timeout=5)
        self._socket.close()

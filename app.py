#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP-слой: интерфейс, действия игроков, ход агента, состояние."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from engine import Engine, GameError

HERE = Path(__file__).resolve().parent
ENGINE = Engine()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, ctype: str, body: bytes) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code: int = 200) -> None:
        self._send(code, "application/json; charset=utf-8",
                   json.dumps(obj, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        try:
            if path in ("/", "/index.html"):
                self._send(200, "text/html; charset=utf-8",
                           (HERE / "index.html").read_bytes())
            elif path == "/state":
                self._json(ENGINE.snapshot())
            elif path == "/events":
                after = 0
                for part in query.split("&"):
                    if part.startswith("after="):
                        after = int(part[6:] or 0)
                self._json(ENGINE.events_after(after))
            else:
                self._send(404, "text/plain; charset=utf-8", b"not found")
        except Exception as exc:  # noqa: BLE001
            self._json({"error": str(exc)}, 500)

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length)
        path = self.path.split("?", 1)[0]
        try:
            payload = json.loads(raw.decode("utf-8")) if raw else {}
        except Exception:
            payload = {}
        try:
            if path == "/start":
                self._json(ENGINE.start())
            elif path == "/mode":
                self._json(ENGINE.choose_mode(str(payload.get("mode", ""))))
            elif path == "/cat":
                self._json(ENGINE.choose_cat(payload.get("index")))
            elif path == "/mouse":
                self._json(ENGINE.choose_mouse(
                    str(payload.get("player", "")), payload.get("model"),
                    payload.get("name")))
            elif path == "/swing":
                self._json(ENGINE.choose_swing(payload.get("index")))
            elif path == "/take":
                self._json(ENGINE.human_take(payload.get("amount")))
            elif path == "/stop":
                self._json(ENGINE.stop())
            elif path == "/announce":
                ENGINE.announce(str(payload.get("phrase", "")))
                self._json({"ok": True})
            elif path == "/agent_take":
                self._json(ENGINE.agent_take(
                    payload.get("amount"), str(payload.get("phrase", ""))))
            else:
                self._send(404, "text/plain; charset=utf-8", b"not found")
        except GameError as exc:
            self._json({"error": str(exc)}, 400)
        except Exception as exc:  # noqa: BLE001
            self._json({"error": str(exc)}, 500)

    def log_message(self, fmt, *args):
        print("%s %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", 8080), Handler)
    print("http://127.0.0.1:8080", flush=True)
    srv.serve_forever()

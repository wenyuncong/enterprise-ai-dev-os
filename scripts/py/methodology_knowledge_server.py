#!/usr/bin/env python3
"""Loopback-only server for the methodology local action console."""

from __future__ import annotations

import argparse
import hmac
import json
import secrets
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from methodology_command_catalog import validate_catalog
from methodology_console_actions import ActionError, ActionRunner
from methodology_command_dashboard import TOKEN_PLACEHOLDER


class ConsoleHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def create_server(root: Path, host: str = "127.0.0.1", port: int = 8766) -> ConsoleHTTPServer:
    if host != "127.0.0.1":
        raise ValueError("The methodology console may bind only to 127.0.0.1")
    root = Path(root).resolve()
    errors = validate_catalog(root)
    if errors:
        raise ValueError("Invalid command catalog: " + "; ".join(errors))
    knowledge_root = root / "knowledge"
    if not (knowledge_root / "console.html").is_file():
        raise ValueError("knowledge/console.html is missing; run commands.generate first")
    runner = ActionRunner(root)
    token = secrets.token_urlsafe(32)

    class Handler(SimpleHTTPRequestHandler):
        server_version = "MethodologyConsole/1.0"

        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(knowledge_root), **kwargs)

        def end_headers(self) -> None:
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                "connect-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'",
            )
            super().end_headers()

        def _json(self, status: int, payload: dict) -> None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def _host_allowed(self) -> bool:
            expected = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if self.headers.get("Host", "") not in expected:
                self._json(403, {"error": "Loopback Host header required"})
                return False
            return True

        def _token_allowed(self, supplied: str | None = None) -> bool:
            candidate = supplied or self.headers.get("X-Console-Token", "")
            if not candidate or not hmac.compare_digest(candidate, token):
                self._json(403, {"error": "Valid console session token required"})
                return False
            return True

        def _origin_allowed(self) -> bool:
            value = self.headers.get("Origin") or self.headers.get("Referer") or ""
            parsed = urlsplit(value)
            origin = f"{parsed.scheme}://{parsed.netloc}" if parsed.scheme and parsed.netloc else ""
            allowed = {f"http://127.0.0.1:{self.server.server_port}", f"http://localhost:{self.server.server_port}"}
            if origin not in allowed:
                self._json(403, {"error": "Same-origin console request required"})
                return False
            return True

        def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
            if not self._host_allowed():
                return
            parsed = urlsplit(self.path)
            path = parsed.path
            if not path.startswith("/api/"):
                if path == "/console.html":
                    content = (knowledge_root / "console.html").read_text(encoding="utf-8").replace(TOKEN_PLACEHOLDER, token)
                    data = content.encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                super().do_GET()
                return
            if not self._token_allowed():
                return
            try:
                if path == "/api/overview":
                    self._json(200, runner.overview())
                    return
                if path == "/api/jobs":
                    self._json(200, {"jobs": runner.list_jobs()})
                    return
                parts = path.strip("/").split("/")
                if len(parts) >= 3 and parts[0] == "api" and parts[1] == "jobs":
                    job_id = parts[2]
                    if len(parts) == 3:
                        self._json(200, {"job": runner.get_job(job_id)})
                        return
                    if len(parts) == 4 and parts[3] == "log":
                        values = parse_qs(parsed.query)
                        try:
                            offset = int(values.get("offset", ["0"])[0])
                        except ValueError:
                            raise ActionError(400, "offset must be an integer") from None
                        self._json(200, runner.read_log(job_id, offset=offset))
                        return
                    if len(parts) == 4 and parts[3] == "download":
                        log_path = runner.log_path(job_id)
                        self.send_response(200)
                        self.send_header("Content-Type", "text/plain; charset=utf-8")
                        self.send_header("Content-Length", str(log_path.stat().st_size))
                        self.send_header("Content-Disposition", f'attachment; filename="{job_id}.log"')
                        self.end_headers()
                        with log_path.open("rb") as stream:
                            while chunk := stream.read(65536):
                                self.wfile.write(chunk)
                        return
                self._json(404, {"error": "API route not found"})
            except ActionError as exc:
                self._json(exc.status, {"error": exc.message})
            except Exception as exc:
                self._json(500, {"error": f"Console request failed: {type(exc).__name__}"})

        def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
            if not self._host_allowed():
                return
            if urlsplit(self.path).path != "/api/actions":
                self._json(404, {"error": "API route not found"})
                return
            if not self._origin_allowed():
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                self._json(400, {"error": "Invalid Content-Length"})
                return
            if length <= 0 or length > 8192:
                self._json(413, {"error": "JSON body must be between 1 and 8192 bytes"})
                return
            try:
                payload = json.loads(self.rfile.read(length).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._json(400, {"error": "Valid JSON body required"})
                return
            if not self._token_allowed(payload.get("sessionToken")):
                return
            action_id = payload.get("actionId")
            if not isinstance(action_id, str):
                self._json(400, {"error": "actionId string required"})
                return
            try:
                job = runner.start(action_id, confirm=payload.get("confirm") is True)
                self._json(202, {"job": job})
            except ActionError as exc:
                self._json(exc.status, {"error": exc.message})
            except Exception as exc:
                self._json(500, {"error": f"Action could not start: {type(exc).__name__}"})

        def log_message(self, format: str, *args) -> None:
            # Keep normal access logs, but never print the session token.
            super().log_message(format, *args)

    server = ConsoleHTTPServer((host, port), Handler)
    server.console_token = token
    server.action_runner = runner
    server.project_root = root
    return server


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the methodology local knowledge center on loopback only.")
    parser.add_argument("--project-root", default=str(Path(__file__).resolve().parents[2]))
    parser.add_argument("--port", type=int, default=8766)
    args = parser.parse_args(argv)
    if not 0 <= args.port <= 65535:
        parser.error("port must be between 0 and 65535")
    server = create_server(Path(args.project_root), port=args.port)
    url = f"http://127.0.0.1:{server.server_address[1]}/console.html"
    print("METHODOLOGY_CONSOLE_READY=1", flush=True)
    print(f"METHODOLOGY_CONSOLE_URL={url}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        server.action_runner.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""Authenticated HTTP/JSON transport for the direct ChatGPT data interface."""
from __future__ import annotations

import json
import logging
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from .chatgpt_data_contract import DATASET_KEYS, ContractError
from .chatgpt_data_interface import ChatGptDataError, ChatGptDataInterface

LOGGER = logging.getLogger("openfooty.chatgpt_data_api")
MAX_BODY_BYTES = 5 * 1024 * 1024
API_VERSION = "v1"


class ChatGptDataRequestHandler(BaseHTTPRequestHandler):
    server_version = "OpenFootyChatGptData/1.0"
    interface: ChatGptDataInterface

    def log_message(self, format: str, *args: Any) -> None:
        LOGGER.info("%s %s", self.command, urlparse(self.path).path)

    def _send(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, code: str, message: str) -> None:
        self._send(status, {"error": {"code": code, "message": message}})

    def _authorized(self) -> bool:
        header = self.headers.get("Authorization", "")
        token = header[7:].strip() if header.lower().startswith("bearer ") else ""
        try:
            self.interface.authenticate(token)
            return True
        except PermissionError:
            self._error(HTTPStatus.UNAUTHORIZED, "UNAUTHORIZED", "A valid bearer token is required.")
            return False

    def _body(self) -> dict[str, Any] | None:
        raw_length = self.headers.get("Content-Length", "0")
        try:
            length = int(raw_length)
        except ValueError:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", "Invalid Content-Length.")
            return None
        if length <= 0:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", "A JSON body is required.")
            return None
        if length > MAX_BODY_BYTES:
            self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "PAYLOAD_TOO_LARGE", "Body is too large.")
            return None
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_JSON", "Body must be valid JSON.")
            return None
        if not isinstance(payload, dict):
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", "Body must be a JSON object.")
            return None
        return payload

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            self._send(HTTPStatus.OK, {"status": "ok", "api_version": API_VERSION})
            return
        if not self._authorized():
            return
        if parsed.path == f"/{API_VERSION}/datasets":
            self._send(HTTPStatus.OK, {
                "api_version": API_VERSION,
                "datasets": [
                    {"dataset": dataset, "key": list(keys)}
                    for dataset, keys in sorted(DATASET_KEYS.items())
                ],
            })
            return
        if parsed.path.startswith(f"/{API_VERSION}/batches/"):
            batch_id = parsed.path.rsplit("/", 1)[-1]
            try:
                self._send(HTTPStatus.OK, self.interface.verify(batch_id))
            except ChatGptDataError as error:
                self._error(HTTPStatus.NOT_FOUND, error.code, str(error))
            return
        if parsed.path == f"/{API_VERSION}/read":
            query = parse_qs(parsed.query)
            dataset = (query.get("dataset") or [""])[0]
            filters: dict[str, str] = {}
            if query.get("filter"):
                try:
                    decoded = json.loads(query["filter"][0])
                except json.JSONDecodeError:
                    self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", "filter must be JSON.")
                    return
                if not isinstance(decoded, dict):
                    self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", "filter must be an object.")
                    return
                filters = decoded
            try:
                self._send(HTTPStatus.OK, self.interface.read(
                    dataset,
                    filters=filters,
                    as_of_utc=(query.get("as_of_utc") or [None])[0],
                    limit=int((query.get("limit") or ["100"])[0]),
                    offset=int((query.get("offset") or ["0"])[0]),
                ))
            except (ChatGptDataError, ContractError, ValueError) as error:
                self._error(HTTPStatus.BAD_REQUEST, getattr(error, "code", "INVALID_REQUEST"), str(error))
            return
        self._error(HTTPStatus.NOT_FOUND, "NOT_FOUND", "Unknown endpoint.")

    def do_POST(self) -> None:
        if not self._authorized():
            return
        parsed = urlparse(self.path)
        body = self._body()
        if body is None:
            return
        try:
            if parsed.path == f"/{API_VERSION}/read":
                result = self.interface.read(
                    str(body.get("dataset") or ""),
                    filters=body.get("filters"),
                    as_of_utc=body.get("as_of_utc"),
                    limit=int(body.get("limit", 100)),
                    offset=int(body.get("offset", 0)),
                )
            elif parsed.path == f"/{API_VERSION}/missing":
                result = self.interface.missing(
                    competition_id=str(body.get("competition_id") or ""),
                    season_id=str(body.get("season_id") or ""),
                )
            elif parsed.path == f"/{API_VERSION}/reconcile":
                result = self.interface.reconcile(body)
            elif parsed.path == f"/{API_VERSION}/submit":
                result = self.interface.submit(body)
            else:
                self._error(HTTPStatus.NOT_FOUND, "NOT_FOUND", "Unknown endpoint.")
                return
            self._send(HTTPStatus.OK, result)
        except ChatGptDataError as error:
            status = {
                "BATCH_CONFLICT": HTTPStatus.CONFLICT,
                "BATCH_NOT_FOUND": HTTPStatus.NOT_FOUND,
                "PAYLOAD_TOO_LARGE": HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
            }.get(error.code, HTTPStatus.BAD_REQUEST)
            self._error(status, error.code, str(error))
        except ContractError as error:
            self._error(HTTPStatus.UNPROCESSABLE_ENTITY, error.code, str(error))
        except (TypeError, ValueError) as error:
            self._error(HTTPStatus.BAD_REQUEST, "INVALID_REQUEST", str(error))
        except Exception:
            LOGGER.exception("Unhandled ChatGPT data API error")
            self._error(HTTPStatus.INTERNAL_SERVER_ERROR, "INTERNAL_ERROR", "Internal server error.")


def build_server(
    interface: ChatGptDataInterface,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> ThreadingHTTPServer:
    handler = type(
        "BoundChatGptDataRequestHandler",
        (ChatGptDataRequestHandler,),
        {"interface": interface},
    )
    return ThreadingHTTPServer((host, port), handler)


def serve(
    interface: ChatGptDataInterface,
    *,
    host: str = "127.0.0.1",
    port: int = 8765,
) -> None:
    server = build_server(interface, host=host, port=port)
    LOGGER.info("ChatGPT data API listening on %s:%s", host, port)
    try:
        server.serve_forever()
    finally:
        server.server_close()

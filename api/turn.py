"""Vercel Python serverless function: WSGI `app`.

POST { "state": <state_json|null>, "command": "<text>" }
->   { "state": ..., "output": "...", "game_over": bool, "score": int, "moves": int }
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import zork


CORS_HEADERS = [
    ("Access-Control-Allow-Origin", "*"),
    ("Access-Control-Allow-Methods", "POST, OPTIONS"),
    ("Access-Control-Allow-Headers", "Content-Type"),
]


def _respond(start_response, status, payload):
    body = json.dumps(payload).encode()
    headers = [
        ("Content-Type", "application/json"),
        ("Content-Length", str(len(body))),
        *CORS_HEADERS,
    ]
    start_response(status, headers)
    return [body]


def app(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET").upper()

    if method == "OPTIONS":
        start_response("204 No Content", CORS_HEADERS)
        return [b""]

    if method != "POST":
        return _respond(start_response, "405 Method Not Allowed", {"error": "POST only"})

    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
        raw = environ["wsgi.input"].read(length) if length else b"{}"
        data = json.loads(raw or b"{}")
        result = zork.turn(data.get("state"), data.get("command") or "")
        return _respond(start_response, "200 OK", result)
    except Exception as e:
        return _respond(start_response, "500 Internal Server Error", {"error": str(e)})

"""Tiny demo API that delegates every authorization decision to OPA.

In OPA terms this app is the Policy Enforcement Point (PEP): it builds an
input document from the request, asks OPA (the Policy Decision Point, PDP)
for a decision, and enforces it. It contains NO authorization logic itself.

Standard library only, so the container needs nothing beyond Python.

Routes:
  GET  /invoices/<id>        -> data.demo.api.decision
  POST /payments             -> data.demo.api.decision
  POST /agent/tools/<tool>   -> data.demo.agent.decision  (header X-Agent-Id)
  GET  /healthz              -> 200
"""

import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OPA_URL = os.environ.get("OPA_URL", "http://localhost:8181")
PORT = int(os.environ.get("PORT", "8080"))


class OpaUnavailable(Exception):
    """OPA could not be reached or returned no decision."""


def _header(headers, name):
    """Case-insensitive header lookup for both dicts and http.server headers."""
    value = headers.get(name)
    if value is None and isinstance(headers, dict):
        for key, val in headers.items():
            if key.lower() == name.lower():
                return val
    return value


def bearer_token(headers):
    """The token from 'Authorization: Bearer <token>', or '' if absent or malformed."""
    value = _header(headers, "Authorization") or ""
    scheme, _, token = value.partition(" ")
    if scheme.lower() != "bearer":
        return ""
    return token.strip()


def build_api_input(method, path, headers):
    return {"method": method, "path": path, "token": bearer_token(headers)}


def build_agent_input(tool, headers, body):
    result = {
        "token": bearer_token(headers),
        "agent_id": _header(headers, "X-Agent-Id") or "",
        "tool": tool,
    }
    if body.get("approval") is not None:
        result["approval"] = body["approval"]
    return result


def query_opa(decision_path, input, opa_url=None):
    """POST the input to OPA's Data API and return the decision object."""
    url = f"{opa_url or OPA_URL}/v1/data/{decision_path}"
    request = urllib.request.Request(
        url,
        data=json.dumps({"input": input}).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=2) as response:
            body = json.load(response)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as err:
        raise OpaUnavailable(str(err)) from err
    if "result" not in body:
        raise OpaUnavailable(f"no decision at {decision_path}")
    return body["result"]


# Fake business data returned when access is granted.
def _invoice(invoice_id):
    return {"invoice": invoice_id, "customer": "Globex (fictional)", "amount": 1250.0}


def _route(method, path):
    """Map a request to (decision_path, kind, detail) or None."""
    parts = [p for p in path.split("/") if p]
    if method == "GET" and len(parts) == 2 and parts[0] == "invoices":
        return "demo/api/decision", "invoice", parts[1]
    if method == "POST" and parts == ["payments"]:
        return "demo/api/decision", "payment", None
    if method == "POST" and len(parts) == 3 and parts[:2] == ["agent", "tools"]:
        return "demo/agent/decision", "agent", parts[2]
    return None


def handle(method, path, headers, body, opa=query_opa):
    """Return (status, payload). Pure function of its inputs, so it's unit-testable."""
    if method == "GET" and path == "/healthz":
        return 200, {"status": "ok"}

    route = _route(method, path)
    if route is None:
        return 404, {"error": "not found"}
    decision_path, kind, detail = route

    if kind == "agent":
        opa_input = build_agent_input(detail, headers, body)
    else:
        opa_input = build_api_input(method, path, headers)

    try:
        decision = opa(decision_path, opa_input)
    except OpaUnavailable:
        # Fail closed: no decision means no access.
        return 503, {"error": "policy engine unavailable"}

    if decision.get("allow") is not True:
        return 403, {"error": "forbidden", "reasons": sorted(decision.get("reasons", []))}

    if kind == "invoice":
        result = _invoice(detail)
    elif kind == "payment":
        result = {"payment": "created (simulated)", "amount": body.get("amount")}
    else:
        result = {"tool": detail, "output": f"simulated result of {detail}"}
    return 200, {"result": result, "decision": decision}


class Handler(BaseHTTPRequestHandler):
    def _serve(self, method):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        try:
            body = json.loads(raw) if raw else {}
        except ValueError:
            body = {}
        if not isinstance(body, dict):
            body = {}
        status, payload = handle(method, self.path, self.headers, body)
        data = json.dumps(payload, indent=2).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
        reasons = payload.get("reasons", "")
        print(f"{method} {self.path} -> {status} {reasons}", file=sys.stderr, flush=True)

    def do_GET(self):
        self._serve("GET")

    def do_POST(self):
        self._serve("POST")

    def do_DELETE(self):
        self._serve("DELETE")

    def log_message(self, *args):
        pass  # one line per request is printed in _serve


if __name__ == "__main__":
    print(f"demo app on :{PORT}, OPA at {OPA_URL}", file=sys.stderr, flush=True)
    ThreadingHTTPServer(("", PORT), Handler).serve_forever()

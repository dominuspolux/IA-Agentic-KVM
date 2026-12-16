"""Small, synchronous MCP server. JSON-RPC 2.0 over newline-delimited stdio."""
import json

LIMIT = 64 * 1024
MODERN = "2026-07-28"
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
PREFIX = "io.modelcontextprotocol/"
INFO = {"name": "pollux-sentinel", "version": "0.1.0"}
CAPS = {"tools": {"listChanged": False}}
DESCRIPTIONS = {
    "pollux_status": "Read Pi health and HDMI timing evidence. No screen contents.",
    "pollux_diagnose": "Read a new sample and suggest a human check. Never operates the PC.",
}


def tools(mode):
    return [{
        "name": name,
        "description": f"[{mode}] {description} Never infer Windows or render status from HDMI.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        "annotations": {"readOnlyHint": True, "destructiveHint": False,
                        "idempotentHint": True, "openWorldHint": False},
    } for name, description in DESCRIPTIONS.items()]


def error(identifier, code, message, data=None):
    reason = {"code": code, "message": message}
    if data is not None:
        reason["data"] = data
    return {"jsonrpc": "2.0", "id": identifier, "error": reason}


def unique(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate field")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("Non-finite number")


class Session:
    def __init__(self, query, mode):
        self.query, self.mode = query, mode
        self.version = None
        self.ready = False

    def handle(self, request):
        if (not isinstance(request, dict) or request.get("jsonrpc") != "2.0"
                or not isinstance(request.get("method"), str)):
            return error(None, -32600, "Invalid request")
        method = request["method"]
        params = request.get("params", {})
        if "id" not in request:
            if method == "notifications/initialized" and self.version and isinstance(params, dict):
                self.ready = True
            return None
        identifier = request["id"]
        if type(identifier) not in (int, str):
            return error(None, -32600, "Invalid request ID")

        def invalid():
            return error(identifier, -32602, "Invalid parameters")

        if not isinstance(params, dict) or not isinstance(params.get("_meta", {}), dict):
            return invalid()
        meta = params.get("_meta", {})
        modern = method == "server/discover" or any(
            PREFIX + field in meta for field in ("protocolVersion", "clientCapabilities", "clientInfo"))

        def ok(result):
            if modern:
                result = {**result, "resultType": "complete", "_meta": {PREFIX + "serverInfo": INFO}}
            return {"jsonrpc": "2.0", "id": identifier, "result": result}

        if modern:
            revision = meta.get(PREFIX + "protocolVersion")
            if not isinstance(revision, str) or not isinstance(meta.get(PREFIX + "clientCapabilities"), dict):
                return invalid()
            if revision != MODERN:
                return error(identifier, -32022, "Unsupported protocol version",
                             {"supported": [MODERN, *LEGACY], "requested": revision[:32]})
            if method == "server/discover":
                return ok({"supportedVersions": [MODERN, *LEGACY], "capabilities": CAPS})
        elif method == "initialize":
            revision = params.get("protocolVersion")
            client = params.get("clientInfo")
            if (self.version or not isinstance(revision, str)
                    or not isinstance(params.get("capabilities"), dict)
                    or not isinstance(client, dict)
                    or not all(isinstance(client.get(k), str) for k in ("name", "version"))):
                return invalid()
            self.version = revision if revision in LEGACY else LEGACY[0]
            return ok({"protocolVersion": self.version, "serverInfo": INFO, "capabilities": CAPS})
        elif not self.ready and method != "ping":
            return error(identifier, -32600, "Initialize the session first")

        if method == "ping":
            return ok({})
        if method == "tools/list":
            if set(params) - {"_meta", "cursor"} or params.get("cursor") not in (None, ""):
                return invalid()
            entries = tools(self.mode)
            if not modern and self.version == "2024-11-05":
                for tool in entries:
                    tool.pop("annotations")
            return ok({"tools": entries})
        if method != "tools/call":
            return error(identifier, -32601, "Method not found")
        name = params.get("name")
        if (set(params) - {"_meta", "name", "arguments"} or not isinstance(name, str)
                or name not in DESCRIPTIONS or params.get("arguments", {}) != {}):
            return invalid()
        try:
            sample = self.query(name)
            result = {"isError": False, "content": [
                {"type": "text", "text": json.dumps(sample, allow_nan=False, sort_keys=True)}
            ]}
            if modern or self.version in LEGACY[:2]:
                result["structuredContent"] = sample
            return ok(result)
        except Exception:
            # Hardware errors must never expose environment details to the caller.
            return ok({"isError": True, "content": [{"type": "text", "text": "Observation failed."}]})


def serve(source, target, query, mode):
    session = Session(query, mode)
    while True:
        line = source.readline(LIMIT + 1)
        if not line:
            return
        if len(line) > LIMIT:
            while line and not line.endswith(b"\n"):
                line = source.readline(LIMIT + 1)
            response = error(None, -32700, "Frame too large")
        else:
            try:
                request = json.loads(line.decode("utf-8"), object_pairs_hook=unique,
                                     parse_constant=reject_constant)
                response = session.handle(request)
            except (ValueError, RecursionError, OverflowError):
                response = error(None, -32700, "Invalid JSON")
        if response is not None:
            target.write(json.dumps(response, allow_nan=False, separators=(",", ":")).encode("ascii") + b"\n")
            target.flush()

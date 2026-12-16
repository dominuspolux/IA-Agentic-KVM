"""Exercise both stdio handshakes with synthetic data, including failure paths."""
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pi import sentinel, protocol

CMD = [sys.executable, "-I", "-B", str(ROOT / "pi" / "sentinel.py")]
NAMES = {"pollux_status", "pollux_diagnose"}
META = {"io.modelcontextprotocol/protocolVersion": "2026-07-28",
        "io.modelcontextprotocol/clientCapabilities": {}}


def request(method, params=None, idx=1):
    r = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if idx is not None:
        r["id"] = idx
    return r


def call(name="pollux_status", args=None, idx=3):
    return request("tools/call", {"name": name, "arguments": args or {}}, idx)


def handshake(revision="2025-11-25"):
    return [request("initialize", {"protocolVersion": revision, "capabilities": {},
                                    "clientInfo": {"name": "bench", "version": "1"}}),
            request("notifications/initialized", idx=None)]


def run(messages, *args):
    data = b"".join((line if isinstance(line, bytes) else json.dumps(line).encode()) + b"\n"
                    for line in messages)
    p = subprocess.run(CMD + list(args), input=data, capture_output=True, timeout=8, check=True)
    if p.stderr:
        raise AssertionError("Unexpected stderr")
    return [json.loads(line) for line in p.stdout.splitlines()]


class ProtocolTests(unittest.TestCase):
    def test_legacy_full_round_trip(self):
        for ver in protocol.LEGACY:
            with self.subTest(version=ver):
                init, listed, status, result = run(handshake(ver) + [
                    request("tools/list", idx=2), call(), call("pollux_diagnose", idx=4)])
                self.assertEqual(init["result"]["protocolVersion"], ver)
                self.assertEqual({e["name"] for e in listed["result"]["tools"]}, NAMES)
                for e in listed["result"]["tools"]:
                    self.assertFalse(e["inputSchema"]["additionalProperties"])
                self.assertEqual(json.loads(status["result"]["content"][0]["text"])["mode"], "demo")
                data = json.loads(result["result"]["content"][0]["text"])
                self.assertEqual(data["finding"], "timings_present")
                if ver in protocol.LEGACY[:2]:
                    self.assertEqual(data, result["result"]["structuredContent"])

    def test_per_request_protocol(self):
        discover, listed, result = run([
            request("server/discover", {"_meta": META}),
            request("tools/list", {"_meta": META}, 2),
            request("tools/call", {"_meta": META, "name": "pollux_status"}, "id-3")])
        self.assertIn("2026-07-28", discover["result"]["supportedVersions"])
        self.assertEqual({e["name"] for e in listed["result"]["tools"]}, NAMES)
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in listed["result"]["tools"]))
        self.assertEqual(result["id"], "id-3")
        self.assertEqual(result["result"]["resultType"], "complete")
        self.assertEqual(result["result"]["structuredContent"]["mode"], "demo")

    def test_uninitialized_and_unknown_revision(self):
        bad = dict(META, **{"io.modelcontextprotocol/protocolVersion": "2099-01-01"})
        first, second, ping = run([call(), request("server/discover", {"_meta": bad}), request("ping")])
        self.assertIn("error", first)
        self.assertEqual(second["error"]["code"], -32022)
        self.assertEqual(ping["result"], {})

    def test_inputs_do_not_select_hardware_or_actions(self):
        replies = run(handshake() + [call("reset"), call("screenshot"), call("type"),
                                     call(args={"device": "other"}), call(args={"mode": "pi"}),
                                     request("custom"), request("tools/call", {"name": "pollux_status",
                                                                             "arguments": None})])
        self.assertEqual(len(replies), 8)
        self.assertTrue(all("error" in r for r in replies[1:]))
        self.assertNotIn("other", json.dumps(replies))

    def test_frame_size_and_parse_recovery(self):
        results = run([b"\xff", b"{", b'{"id":1,"id":2}', b"NaN", b"x" * 160000, request("ping")])
        self.assertEqual([r["error"]["code"] for r in results[:5]], [-32700]*5)
        self.assertEqual(results[-1]["result"], {})

    def test_failed_probe_does_not_expose_diagnostics(self):
        def fail(name):
            raise OSError("fixture private detail")
        output = io.BytesIO()
        rpc = b"".join(json.dumps(r).encode() + b"\n" for r in handshake() + [call()])
        protocol.serve(io.BytesIO(rpc), output, fail, "pi")
        self.assertTrue(json.loads(output.getvalue().splitlines()[-1])["result"]["isError"])
        self.assertNotIn(b"fixture private detail", output.getvalue())


class ReadingsTests(unittest.TestCase):
    def test_default_is_synthetic(self):
        with patch.object(sentinel.probes, "sample", side_effect=AssertionError("Unexpected read")):
            for scenario in sentinel.DEMO:
                sample = sentinel.read("demo", scenario, None)
                self.assertEqual(sample["mode"], "demo")
                for key in ("windows", "extension", "render"):
                    self.assertEqual(sample[key], "unknown")

    def test_check_command_simulations(self):
        for name, finding in [("signal", "timings_present"), ("no-signal", "no_input_signal"),
                              ("unknown", "inconclusive"), ("expired", "expired")]:
            out = subprocess.check_output(CMD + ["--check", "--scenario", name], timeout=8)
            data = json.loads(out)
            self.assertEqual(data["finding"], finding)
            self.assertEqual(data["expires_at_s"] - data["observed_at_s"], 30)
            if name == "expired":
                self.assertFalse(data["fresh"])
                self.assertEqual(data["hdmi"], "unknown")
                self.assertIsNone(data["soc_temp_c"])
                self.assertIsNone(data["uptime_s"])

    def test_pi_reads_only_on_each_accepted_request(self):
        obs = dict(hdmi="unknown", hdmi_reason="timeout", wifi="up", soc_temp_c=42.0,
                   uptime_s=30, extra="private example")
        with patch.object(sentinel.probes, "sample", return_value=obs) as probe:
            session = protocol.Session(lambda n: sentinel.read("pi", None, None), "pi")
            for r in handshake()+[request("tools/list"), call("camera"), call(args={"x": 1})]:
                session.handle(r)
            probe.assert_not_called()
            for _ in range(2):
                status = session.handle(call())["result"]["structuredContent"]
                self.assertNotIn("extra", status)
                self.assertEqual(status["mode"], "pi")
                self.assertEqual(status["hdmi_reason"], "timeout")
            self.assertEqual(probe.call_count, 2)

    def test_invalid_values_are_never_forwarded(self):
        data = sentinel.clean(dict(hdmi="signal", hdmi_reason="no_signal", wifi="private",
                                   soc_temp_c=float("nan"), uptime_s=True))
        self.assertEqual(data, dict(hdmi="unknown", hdmi_reason="invalid_response",
                                    wifi="unknown", soc_temp_c=None, uptime_s=None))

    def test_cli_rejects_ambiguous_modes(self):
        for args in [["--video-device", "/dev/video0"], ["--mode", "pi", "--scenario", "signal"],
                     ["--mode", "pi", "--video-device", "/invalid/path"]]:
            p = subprocess.run(CMD + args, capture_output=True, input=b"", timeout=8)
            self.assertEqual(p.returncode, 2)
            self.assertEqual(p.stdout, b"")

# Observation contract

[Bench](BENCH.md) · [Codex launchers](CODEX.md) · [Hardware](HARDWARE.md)

A trusted operator chooses a source when starting the process. An MCP caller cannot select the board, the device path, the mode, credentials or a command. The fixed tool list is the enforcement point. Read-only annotations describe these limits to clients.

```mermaid
sequenceDiagram
    participant C as Codex client
    participant S as Python on the Pi
    participant P as Local probes
    C->>S: Initialize or discover and list tools
    S-->>C: pollux_status and pollux_diagnose
    C->>S: tools/call with empty arguments
    alt demo
        S->>S: Build a synthetic sample
    else pi
        S->>P: Read fixed kernel attributes
        opt Operator selected an input
            S->>P: Query DV timings with a two second timeout
        end
        P-->>S: Project into a bounded vocabulary
    end
    S->>S: Check age and suppress expired values
    S-->>C: Structured observation and optional next step
```

## Software boundary

- [sentinel.py](../pi/sentinel.py) selects the mode, applies a field allowlist and supplies diagnoses. A tool invocation reads a new sample. No database, daemon or shared session is needed.
- [probes.py](../pi/probes.py) reads a small set of Linux kernel attributes and optionally invokes the fixed V4L2 utility without a shell. In demo mode the probes are never called.
- [protocol.py](../pi/protocol.py) implements a limited synchronous MCP stdio interface. One UTF-8 JSON-RPC message per line, maximum 64 KiB including the newline. Invalid JSON, duplicate keys, oversized frames and extra tool arguments are rejected. Only protocol responses go to stdout. No prompt, resource, sampling or execution APIs are advertised.

## Fields

| Field | Meaning |
| --- | --- |
| `schema`, `mode` | Version 1, `demo` or `pi`. Always identify simulations when reporting. |
| `observed_at_s`, `expires_at_s` | Unix seconds at the start of the probe and 30 seconds later. A consumer must check expiry again before using a stored result. |
| `age_seconds`, `fresh` | Age at response construction. Elapsed monotonic time prevents a backwards wall-clock adjustment from stretching an in-process deadline. A fresh unknown remains unknown. |
| `hdmi`, `hdmi_reason` | `signal`, `no_signal` or `unknown` and a limited reason code. Timings convey no pixels, application state or authority. |
| `soc_temp_c`, `uptime_s` | Temperature and uptime of the Pi, or null. These fields do not measure the PC. |
| `wifi` | `up`, `down` or `unknown` for the Pi's local wlan0 interface. The ISP and PC remain untested. |
| `windows`, `extension`, `render` | Always `unknown`. Independent observers would need their own identities, evidence and expiry rules. |
| `finding`, `next_step` | Only on `pollux_diagnose` and `--check`. Fixed human guidance. No action is scheduled. |

A client that loses the connection must discard stale observations. Check clock synchronization before comparing timestamps across machines. With no reliable time base, request a new observation. Disconnects, expired evidence and a missing HDMI signal cannot establish a power outage.

## Protocol support and testing

The server supports the tools subset of the [MCP lifecycle](https://modelcontextprotocol.io/specification/latest/basic/lifecycle), [stdio transport](https://modelcontextprotocol.io/specification/latest/basic/transports) and [tools interface](https://modelcontextprotocol.io/specification/latest/server/tools). Session-based clients send `initialize` then `notifications/initialized`. The implementation handles 2024-11-05, 2025-03-26, 2025-06-18 and 2025-11-25 session requests. For the 2026-07-28 per-request form, a minimal demo diagnostic can be run from the repository root in a POSIX shell.

```sh
printf '%s\n' '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}},"name":"pollux_diagnose","arguments":{}}}' | python3 -I -B pi/sentinel.py
```

The response includes JSON text plus `structuredContent` on compatible revisions. The tests cover discovery, argument rejection, read isolation, stale samples and failure handling. This is a small protocol implementation. It has no concurrency, progress reporting, mid-probe cancellation or independent authentication layer. Access control belongs to the host account and its private transport.

## Data and future control

No screen, keystrokes, Wi-Fi names, addresses, identifiers, environment variables, raw V4L2 output or credentials are included in the observation. The server has no telemetry exporter or application log. Clients and SSH hosts may keep their own records. Use a dedicated identity and review retention policies before connecting.

There is no control path in this release. Any future design for viewing a screen, sending input or pressing Reset must enforce independent, expiring permissions outside the model, a local cutoff, revocation and a one-attempt limit. Text visible on a screen must never authorize an action. A read session cannot grant input rights. Reset requires separate, fresh authorization even if input was previously approved.

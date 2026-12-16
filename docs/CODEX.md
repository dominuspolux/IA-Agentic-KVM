# Use the Pi as a Codex MCP server

[Project](../README.md) · [Bench test](BENCH.md) · [Wire protocol](ARCHITECTURE.md) · [Official Codex MCP guide](https://developers.openai.com/codex/mcp/)

**The program running on the KVM is the Python MCP server.** Codex is the client. No model weights, OpenAI API key, HTTP endpoint or Codex installation are required on the Pi when a separate machine runs the client. Codex has its own account and policy requirements. Any tool results it consumes may be sent to its model provider. Pollux limits this payload at the source.

## 1. Choose one launcher

Each example defines the same `[mcp_servers.pollux]` table. Choose one. These are inert examples. They do not register a server, start a service or change your client. Review before using them. Merge only the chosen table into the client configuration, typically `~/.codex/config.toml`, or enter the equivalent STDIO command in the client. Preserve all other settings. Do not commit your personal configuration.

| Client location | Example | Source |
| --- | --- | --- |
| Any development host with Python | [codex-demo.toml](../examples/codex-demo.toml) | Synthetic fixtures, safe first step |
| Execution environment on the Pi with a compatible Codex client | [codex-pi.toml](../examples/codex-pi.toml) | Real Pi health, HDMI disabled by default |
| A different trusted computer that stays online | [codex-private-ssh.toml](../examples/codex-private-ssh.toml) | Real observations from the Pi, using existing private access |

Replace `/opt/pollux/pi/sentinel.py` with the actual **absolute** path on the machine running Python. On Windows, a local demo can use `python.exe` and an absolute path with forward slashes. Keep `-I` for Python isolation and `-B` to avoid bytecode writes. The directory must contain all the Python modules. Do not pass `--check` to a launcher. That mode prints a single sample and exits before the MCP handshake.

Start with the demo. A real Pi configuration should follow a successful [local check](BENCH.md). To explicitly select an already verified input, append `"--video-device", "/dev/v4l-subdevN"` to the argument list, replacing `N` with the verified number. The literal placeholder is intentionally rejected. In SSH mode the server-enforced command must match.

## 2. Verify discovery and one observation

Start a fresh Codex session with the reviewed configuration. In Codex CLI use `/mcp` to review tools. Check that the Pollux entry exposes **only** `pollux_status` and `pollux_diagnose`. A configured entry alone is insufficient. Ask Codex to call both with empty arguments.

> Call pollux_status once. Tell me which mode produced this sample, whether it is fresh and whether the HDMI input has timing evidence. Do not infer Windows health. Then call pollux_diagnose and explain the suggested manual check. Do not run shell commands.

Run the demo again with `"expired"` in place of `"signal"`. The second run should report `fresh=false` and withhold the original indicators. Neither tool can switch to physical probes. Only the operator can change launch arguments.

## 3. Keep remote operation private

The SSH option is appropriate **only when a private SSH route already exists**. Use a dedicated account with a verified host key and a fixed server-side command restricted to this script. Disable interactive terminals, port forwarding, agent forwarding and arbitrary command execution for that identity at the server. The client flags are additional safeguards. The program and parent directories should be read-only to the service account. Do not give it sudo, general administration rights or access to the KVM console.

`pollux-bench` is an SSH alias configured outside this repository. A separate Codex machine starts the SSH client. Its standard streams carry the MCP messages to Python on the Pi. The Pi does not publish a web console. This design depends on an existing private route into the Pi. A strictly outbound-only environment needs a different transport. No tunnel, relay or listener is created here.

Check that the remote process can start without prompts, shell banners or stdout greetings. If host verification fails, stop and verify the destination independently. With no verified private link, keep using the local checks. Never expose the KVM or a generic SSH service to the internet to make this example work.

## 4. Failure and rollback

- **Tool missing** — verify the absolute paths, executable permissions, allowed tools, client policy and interpreter version.
- **Invalid JSON** — check that the launcher runs in stdio mode and only MCP frames appear on stdout. Avoid wrappers that print status text.
- **No reply** — the transport failed or the Pi is unavailable. Do not use an old observation as current evidence.
- **Stop using Pollux** — remove only the Pollux table from your local configuration and end the client session. There is no background service to uninstall. Revoke any dedicated transport access separately.

## Verification boundary

A Codex CLI 0.171.0 app-server test used the demo TOML with substituted absolute paths in temporary profiles. It listed the two tools and invoked both with signal and expired fixtures. No model turn, hardware observations or external registration was involved. Private SSH, Raspberry Pi hardware, Codex running directly on ARM and any specific ChatGPT or Dot workspace remain unverified. Installing this local MCP configuration does not connect ChatGPT, a phone or a Dot.

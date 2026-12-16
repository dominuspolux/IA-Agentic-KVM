# Contributing to IA-Agentic-KVM (Pollux Sentinel)

**English and Spanish are welcome.** You can help without owning a Raspberry Pi. A useful first contribution is a case where an agent could draw the wrong conclusion from a reading.

For example, a Pi reports three minutes of uptime after you lose access to a render. Which device restarted? The reading tells you how long the Pi has been up. The workstation and its render are still unaccounted for.

## Share feedback

Search the [open issues](https://github.com/dominuspolux/IA-Agentic-KVM/issues) first. If you find a match, add your observations there. Otherwise, choose a form.

| Start here | What helps |
| --- | --- |
| [Share a use case](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=01-feedback.yml) | Describe a lost connection, what was at risk and which fact would have changed your next step. |
| [Report a bug or propose a change](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=02-technical.yml) | Give a small example, the expected result and a way to verify it. Label simulated results, bench observations and untested ideas separately. |
| [Ask for help](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=03-support.yml) | Identify the test, probe or MCP step that confused you. Summarize what you already tried. |

The [external concept demo](https://ia.ortiz-sd.com/?lang=en) illustrates the broader idea. Its interface and simulated controls are outside this repository. Use GitHub Issues to reach contributors.

## Run the simulated checks

Use Python 3.9 or newer from the repository root. The checks use the standard library and simulated data. They require no hardware, client account or network connection.

```sh
python3 -I -B -m unittest discover -s tests
python3 -I -B pi/sentinel.py --check
```

Check that the first command discovers tests and reports success, and that the second exits successfully. For a failure, share the test name and a short, sanitized description of the mismatch. A passing simulation does not establish how a physical board or a particular MCP client behaves.

## Choose a technical contribution

Read the [hardware notes](docs/HARDWARE.md) and [architecture](docs/ARCHITECTURE.md) before changing what the agent can observe. The current scope covers read-only Raspberry Pi 4 probes and a local Model Context Protocol (MCP) server over standard input and output for clients such as Codex.

| Area | Example to test |
| --- | --- |
| Pi temperature and uptime | Feed a malformed temperature reading into a test. Can the caller still distinguish a valid uptime reading from missing data? |
| Wi-Fi | Simulate a missing `wlan0`. Does the result avoid claiming that the workstation lost internet access? |
| Optional HDMI input | Simulate an unavailable V4L2 query. Can the caller distinguish a failed query from a confirmed loss of signal? |
| MCP over stdio | Send a synthetic request with an unknown tool name. Check that the client receives a protocol error and that diagnostic text stays off stdout. |

## Submit a focused patch

1. Explain the change from the caller's perspective and link the relevant issue if one exists.
2. Keep dependencies within the Python standard library and preserve Python 3.9 compatibility. Keep probes read-only. Exclude keyboard or mouse injection, power operations and network listeners.
3. Add a reproducible test using synthetic inputs. For a bug, show how the test exposes the original failure. Update the relevant documentation if an observation or its meaning changes.
4. Run both commands above. In the pull request, list the checks you ran, any limitations and what still needs verification on a bench.

## Protect private information

Issues, comments and pull requests are public. Replace real values with fictional examples. Omit email addresses, credentials, client configurations, session details, device identifiers, network addresses, private paths, raw logs and screen captures. Nobody needs remote access to help with a contribution.

For a suspected security issue, use GitHub's private vulnerability reporting option if available. Otherwise, ask for a private reporting channel without posting sensitive details.

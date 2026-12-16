# IA-Agentic-KVM (Pollux Sentinel)

**When your agent loses its desktop connection, can a Raspberry Pi tell you what is still working?**

[Project website in English](https://ia.ortiz-sd.com/?lang=en) · [Hardware and wiring](docs/HARDWARE.md) · [Codex setup](docs/CODEX.md) · [Share bench results](https://github.com/dominuspolux/IA-Agentic-KVM/issues/1)

Pollux Sentinel is a read-only experiment in out-of-band workstation monitoring. A Raspberry Pi runs a small Python server that a Codex client can query through the Model Context Protocol (MCP). The first milestone is to tell the difference between **a missing remote session**, **a missing HDMI signal** and **insufficient evidence**. A video signal alone cannot tell you whether Windows, a browser extension or a render is healthy.

Imagine an overnight render and a browser extension that stops responding. The Pi can independently check the timing signal on a spare GPU output. If the signal is present, the appropriate response is to seek more evidence and protect the job. This prototype has no command to reboot the workstation.

This repository is for people who build Raspberry Pi systems, maintain workstations, integrate agents or want to test that distinction. The [external simulator](https://ia.ortiz-sd.com/?lang=en) presents the broader product concept. Its controls are illustrative. This checkout contains the software and connection plans for the physical bench.

## Try it in two minutes

Run these commands from the repository root with Python 3.9 or newer. The synthetic tests use only the standard library. On Windows, substitute `python` for `python3` if needed.

```sh
python3 -I -B -m unittest discover -s tests
python3 -I -B pi/sentinel.py --check
python3 -I -B pi/sentinel.py --scenario no-signal --check
python3 -I -B pi/sentinel.py --scenario expired --check
```

| Example | What to check |
| --- | --- |
| Default | `mode=demo`, `hdmi=signal`, `finding=timings_present` |
| `no-signal` | `hdmi=no_signal`. The workstation power state remains unconfirmed. |
| `unknown` | `hdmi=unknown`, `finding=inconclusive` |
| `expired` | `fresh=false`. HDMI, Wi-Fi, uptime and temperature are withheld. |

## First test on a Raspberry Pi

Copy the [pi directory](pi/) intact onto a Pi running Raspberry Pi OS. From the directory containing `pi/`, run as an unprivileged user. No HDMI hardware is needed for this step.

```sh
python3 -I -B pi/sentinel.py --mode pi --check
```

Look for `mode=pi`. On a supported system the sample includes the Pi's uptime, SoC temperature and local `wlan0` link state. With no input configured, expect `hdmi_reason=not_configured`. Missing telemetry is reported as unknown or null. No camera, display capture or workstation cable is required.

For the **second test**, follow the [bench plan](docs/HARDWARE.md) and [acceptance checks](docs/BENCH.md). An optional Linux V4L2 probe queries digital video timings on one operator-selected input. Its driver, node and behavior must be confirmed on the specific board. Leave the USB control path disconnected.

## Connect Codex

The Pi hosts the MCP process. Codex can run in the same execution environment, if supported, or on a separate trusted computer with an existing private SSH route. If the only Codex client runs on the workstation you are trying to observe, an outage there would also take away your client.

```mermaid
flowchart LR
    GPU["Workstation GPU"] -->|primary output| Display["Main monitor"]
    GPU -->|spare HDMI| Bridge["HDMI to CSI bridge"]
    Bridge -->|input timings| Pi["Pi 4B running Pollux MCP"]
    Health["Local Pi health"] --> Pi
    Client["Codex on an independent host"] <-->|stdio over existing private SSH| Pi
```

| MCP tool | Arguments | Result |
| --- | --- | --- |
| `pollux_status` | `{}` | A fresh query of the configured source, with time limits and an explanation of HDMI availability |
| `pollux_diagnose` | `{}` | A new reading, a conservative finding and one suggested check for the operator |

Try asking Codex, *“Use pollux_diagnose. Is this a simulated reading? What does it tell us about the HDMI input, and what is still unknown about the PC?”*

[Choose a Codex configuration](docs/CODEX.md) · [Review the safety and data contract](docs/ARCHITECTURE.md)

## What is ready?

- **Implemented** — Python probes, stdio MCP server, simulated fixtures, two argument-free tools and stale-data handling. No Python package installation, model API key, web server or inbound MCP port is needed.
- **Checked in software** — automated tests with simulated sources and a Codex CLI 0.171.0 app-server test using a temporary profile. Both tools returned structured data.
- **Needs a physical bench** — Raspberry Pi OS permissions, Geekworm C790 timing detection, boot output selection, monitor side effects and reliability over the intended private link. PiKVM V4 Plus is a separately documented alternative.
- **Outside this version** — screen pixels, USB keyboard or mouse control, camera capture, power/reset, an OS observer, a cloud relay, ChatGPT and Dot registration.

## Help test the design

Start with [the pinned discussion](https://github.com/dominuspolux/IA-Agentic-KVM/issues/1). We especially need reports about HDMI detection on real hardware and situations where the agent should admit uncertainty. [Report a technical issue](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=02-technical.yml) or [ask for help](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=03-support.yml). English and Spanish are welcome.

Please share only sanitized observations. Omit private logs, credentials, addresses, serial numbers, pictures of real screens and customer data. See [contribution guidelines](CONTRIBUTING.md).

An independent project by **OSD Agencia / Osdera**. This is a public technical preview. A project-wide license has not been selected. Product names identify candidate hardware and software. No vendor endorsement is implied.

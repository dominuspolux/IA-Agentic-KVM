# Raspberry Pi bench protocol

[Wiring](HARDWARE.md) · [Components](../hardware/bom.csv) · [Per-link checklist](../hardware/wiring.csv) · [Codex](CODEX.md)

Use a spare bench or an idle test desktop. Keep the workstation's primary monitor connected directly to the GPU. The first experiments need no USB control, power-button wiring, relay or camera. Never interrupt a live job to run them.

## Phase 0 · No hardware

Run `python3 -I -B -m unittest discover -s tests` from the checkout. Run `python3 -I -B pi/sentinel.py --check --scenario expired`. Confirm that a stale reading hides the previous values. If this fails, stay in simulation.

## Phase 1 · Pi only

Use a compatible Raspberry Pi OS installation with Python 3.9 or newer. Keep the box powered independently, with nothing connected to the workstation. Use a standard account.

```sh
python3 -I -B pi/sentinel.py --mode pi --check
```

Repeat after a short pause. The uptime should advance if available. Temperature may stay constant. The source is `thermal_zone0` only if its type identifies the CPU or SoC. Another thermal-zone layout yields null. The network reading uses [Linux operational state](https://docs.kernel.org/networking/operstates.html) for `wlan0` only. The HDMI status should be `unknown / not_configured`. Verify at least one plausible health reading. A JSON response alone does not prove that a probe succeeded.

## Phase 2 · Video bridge

Use the [A wiring plan](HARDWARE.md) and the [C790 vendor documentation](https://wiki.geekworm.com/C790). Fit the CSI ribbon only with the Pi unpowered, following the board revisions' markings. Confirm the correct input driver has been provisioned independently. Monitor output connectors on a Pi do not accept the workstation's HDMI signal.

The optional probe needs `/usr/bin/v4l2-ctl` and access to the selected V4L2 device. If the tool is already present, use `v4l2-ctl --list-devices` locally to identify candidates. Map the receiver to the correct node using the driver documentation. Keep raw device lists private. Do not guess the node, grant broad privileges, or start a capture stream to satisfy a status check.

After you identify the actual receiver, substitute its numeric suffix for `N` below. Some drivers present a `/dev/videoN` device instead. The program accepts only canonical device names and rejects links.

```sh
python3 -I -B pi/sentinel.py --mode pi --video-device /dev/v4l-subdevN --check
```

| Experiment | Expected outcome | Stop or investigate when |
| --- | --- | --- |
| Receiver without a source | `no_signal` only if the driver explicitly reports ENOLINK | An unsupported query, missing permission or a driver error must remain unknown |
| Known, supported test source | `signal / timings_detected` on repeated checks | Positive timings do not establish readable pixels or the right desktop |
| Source removed on idle test bench | Timings cease or become unknown | A previous positive result remains after the input has settled |
| Main monitor comparison | Same resolution, refresh rate, HDR, VRR and intended layout | The OS changes the primary display or mirrors unexpectedly |
| No input argument | `unknown / not_configured` | Any inferred signal or video utility invocation |

The query uses [VIDIOC_QUERY_DV_TIMINGS](https://docs.kernel.org/userspace-api/media/v4l/vidioc-query-dv-timings.html). `ENOLCK` can mean an unstable signal. An unexpected timing format, timeout or missing utility must never be promoted to a positive signal. Some receivers and drivers will not support this method. The diagnostic utility may require permission to open the node even for a read query. Keep the probe disabled if that access cannot be isolated.

## Phase 3 · Independent client

Verify the [demo configuration](CODEX.md) first. Then try the same two tools with the Pi configuration on a trusted path. Check `mode=pi` and compare each field with a recent local reading. The exchange must work without any code running on the workstation. An SSH outage is a transport failure. It does not prove the workstation is off.

## Share a reproducible result

Record only the Pi model, bridge model, OS and driver versions, test phase, reason code, expected versus actual result and any change to the primary display. Label the report **simulated** or **physical**. Keep identifiers, addresses, raw device output and screen contents private. [Post a sanitized result](https://github.com/dominuspolux/IA-Agentic-KVM/issues/new?template=02-technical.yml).

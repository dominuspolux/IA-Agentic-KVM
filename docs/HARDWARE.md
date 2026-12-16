# IA-Agentic-KVM · Pollux Sentinel hardware

[Software architecture](ARCHITECTURE.md) · [Bill of materials](../hardware/bom.csv) · [Bench wiring](../hardware/wiring.csv)

**First experiment**

Can a second computer report a useful observation while the workstation keeps its primary monitor, keyboard, mouse and power supply? Start with the Raspberry Pi path. The PiKVM path is an alternative for a later comparison. No physical bench has been validated for this project.

The initial build has **no input cable to the workstation**. No part of this experiment uses a front-panel header, ATX adapter, reset line, relay or switched mains outlet. The HDMI link can still change the workstation's display layout. Use a test desktop with a harmless pattern and no valuable active job.

| Question | A · Raspberry Pi | K · PiKVM |
| --- | --- | --- |
| What goes on the bench? | Pi 4B, boot card, matched supply, insulated carrier, C790, CSI ribbon and HDMI cable | V4 Plus, boot card, matched supply, external antenna for wireless CM4 and HDMI cable |
| What can I test first? | The Pi's own telemetry, then the bridge's video timings if the driver supports them | The assembled kit's local input status using its own interface |
| What remains unproven? | Driver compatibility, stability and usable signal from the selected output | An adapter that provides comparable read-only evidence within the kit's access controls |
| What stays unplugged? | Pico, isolation electronics, hardware inhibit and optional accessories | USB OTG, serial console and ATX accessory |

## Read the schedules

Choose **A** or **K**. Add the shared rows marked **BOTH** once. Each part in [bom.csv](../hardware/bom.csv) has an `item_id`. Each row in [wiring.csv](../hardware/wiring.csv) lists the IDs needed for that link. The `MOUNT` carrier is mechanical only. Quantities count required parts, including those expected inside a kit. Check the exact revision and kit contents before pricing or ordering.

| Phase | Bench state | What to do |
| --- | --- | --- |
| `existing` | Already on the desk | Keep H0–H3 intact. Record the current display mode. |
| `observe` | Candidate for the first bench | Prepare only the selected video, storage, power and private connectivity path. |
| `blocked` | Future design | Leave the entire input branch out of the assembly. Dashed lines show its proposed location. |
| `optional` | Separate experiment | Leave sensors and the hub out until the basic observation path works. |

The diagrams show primary signal and supply directions. HDMI also exchanges display capabilities. USB and CSI links include power or control in addition to the illustrated data. These are connection plans. Exact pin positions, harness drawings and PCB fabrication files remain open work.

## A · Raspberry Pi 4B and an HDMI bridge

Use this path for the Python MCP bench. It uses Raspberry Pi OS Lite and requires no PiKVM parts or software. A Codex client can start the Python process locally on the Pi or use an already authorized private SSH session to carry standard input and output. The MCP process needs no public listener. SSH still needs an existing private route to the Pi. A client running only on the workstation would disappear in a workstation outage.

```mermaid
flowchart TB
    mains["Existing workstation supply"] -->|H0| host["Workstation and GPU"]
    host -->|H1 direct video| monitor["Primary monitor"]
    keyboard["Local keyboard"] -->|H2 USB| host
    mouse["Local mouse"] -->|H3 USB| host
    host -->|A6 spare HDMI| bridge["Geekworm C790 HDMI IN"]
    bridge -->|A5 CSI-2 video| pi["Pi 4B CAMERA input"]
    supply["Dedicated 5.1 V supply"] -->|A8 USB-C| pi
    sd["Pi OS Lite microSD"] -->|A4| pi
    pi -->|local process| mcp["Python MCP via stdio"]
    client["Codex on Pi or separate trusted device"] -->|local or private SSH| mcp
    pi ---|A7 Wi-Fi for remote access| lan["Existing private LAN"]
    pi -.->|C2a and C2b future UART| iso["Isolated UART test board"]
    iso -.-> pico["C1 Pico 2 USB device"]
    pico -.->|C3 future HID| inhibit["C4 hardware lock"]
    inhibit -.->|unplugged| host
    extras["Optional B sensors and hub"] -.->|excluded from first bench| pi
    classDef blocked fill:#fff3dd,stroke:#a14c00,color:#502800
    class iso,pico,inhibit blocked
```

### Physical checks before observation

1. **A4 and A5.** Confirm the Pi 4B revision and the [C790](https://wiki.geekworm.com/C790) board revision. With supplies removed, check the 15-contact, 1 mm pitch ribbon and the orientation of each connector against its own drawing. Use the Pi **CAMERA** connector. Leave the display connector unused. The bridge receives power through the ribbon.
2. **A6.** The GPU's spare HDMI output feeds the bridge's **HDMI IN**. The micro-HDMI connectors on the Pi are outputs. Keep the primary monitor directly connected to the GPU. Start by evaluating 720p. Treat 1080p30 as a second target on this two-lane CSI arrangement. Verify both modes on the actual driver and board.
3. **A8.** The Pi uses its own [5.1 V, 3 A USB-C supply](https://www.raspberrypi.com/products/type-c-power-supply/). Check the mechanical support, ventilation, HDMI plug clearance and ribbon strain. Allow room beyond the [Pi board outline](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf). The finished enclosure dimensions are undecided.
4. **A7.** For a remote client, confirm that the Pi can be reached privately without relying on the workstation. Wi-Fi alone grants no access to the box. Keep network identifiers, host keys and connection settings outside project files.

### C · Design boundary for future USB input

The proposed Pico 2 would emulate keyboard and mouse only. It would receive power from workstation USB through C3. The main Pi stays on A8. The [TI ISO7721DEVM](https://www.ti.com/tool/ISO7721DEVM) is an evaluation board for investigating two UART directions. Each transmitter would reach the opposite receiver through one isolator channel. Keep each side on its own 3.3 V supply domain and local return. Confirm terminal assignments and jumpers against the [EVM guide](https://www.ti.com/lit/pdf/SLAU695) for the exact board. HDMI may still connect grounds elsewhere.

C4 requires an independent hardware inhibit that leaves the USB data pair open at boot, on power or transport loss, after permission expires and whenever the local switch blocks access. A [USB switch IC](https://www.ti.com/product/TS3USB221A) alone cannot enforce these rules. Firmware, electrical protection, backfeed analysis, timing, cable integrity and fail-safe behavior all need a dedicated fixture. **C1–C4 stay disconnected.** A successful status query never enables input.

## K · PiKVM V4 Plus alternative

The assembled unit replaces the Pi 4B, C790 and Pico arrangement. It offers a separate comparison of video capture and status reporting. Running the Raspberry Pi Python probe on PiKVM OS and reading the local API require separate compatibility work. The diagram marks that adapter as proposed.

```mermaid
flowchart TB
    mains["Existing workstation supply"] -->|H0| host["Workstation and GPU"]
    host -->|H1 direct video| monitor["Primary monitor"]
    keyboard["Local keyboard"] -->|H2 USB| host
    mouse["Local mouse"] -->|H3 USB| host
    host -->|K2 spare HDMI| kit["PiKVM V4 Plus HDMI IN"]
    supply["Matched 12 V supply"] -->|K1 DC IN| kit
    sd["PiKVM OS microSD"] -->|K6| kit
    kit ---|K4 Wi-Fi and external antenna| lan["Existing private LAN"]
    kit -.->|future status only| adapter["Proposed local adapter"]
    adapter -.->|read-only response| client["Authorized private client"]
    kit -.->|K3 USB-C OTG| inhibit["K5 independent lock"]
    inhibit -.->|unplugged| host
    classDef blocked fill:#fff3dd,stroke:#a14c00,color:#502800
    class inhibit blocked
```

- **K1 and K6.** Check the [V4 Plus specification](https://docs.pikvm.org/v4/v4plus_datasheet.pdf), prepared card and matched barrel adapter. This unit uses a different supply from A. Keep its ATX accessory disconnected.
- **K2.** Use **HDMI IN**. Keep HDMI loop-out unused for this experiment. Verify the primary display after adding a second sink.
- **K4.** Verify a wireless compute module and the [external antenna arrangement](https://docs.pikvm.org/wifi/) for the metal enclosure. Keep the management console and [API](https://docs.pikvm.org/api/) private. No public port forwarding is required.
- **K3 and K5.** The [OTG port](https://docs.pikvm.org/v4/) differs from the serial console. Leave both disconnected from the workstation. The OTG interlock, USB roles, [virtual media](https://docs.pikvm.org/msd/) and every alternate control path need independent review before an input experiment.

## Future read-only bench checks

Run the following from the project root when the corresponding bench is available. Only the first command uses a fictional reading. The second is for the Pi itself with no video node selected. It should leave HDMI unknown even if a cable is attached.

```sh
python3 -I -B pi/sentinel.py --mode demo --scenario expired --check
python3 -I -B pi/sentinel.py --mode pi --check
```

For A, identify which local V4L2 node belongs to the TC358743 bridge using the actual OS and driver documentation. If the node is ambiguous, stop here. On a prepared Pi with the required utility already available, supply the confirmed device path in the local shell variable `BRIDGE_NODE` and run the single observation below. An empty variable stops the command.

```sh
python3 -I -B pi/sentinel.py --mode pi --video-device "${BRIDGE_NODE:?Select the confirmed V4L2 bridge node}" --check
```

The [probe](../pi/probes.py) asks the driver for [digital video timings](https://docs.kernel.org/userspace-api/media/v4l/vidioc-query-dv-timings.html). It neither captures frames nor changes the input mode. The result distinguishes three cases.

| Result | Interpretation |
| --- | --- |
| `signal` | The selected input reports valid timings. Desktop contents and workstation activity remain unknown. |
| `no_signal` | The selected driver explicitly reports no input link. The workstation could still be running. |
| `unknown` | The node was omitted, unavailable, unsupported or inconclusive. Never substitute another camera automatically. |

The temperature and uptime readings refer to the Pi. The Wi-Fi status is the local interface state. Internet reachability, workstation power, Windows, extension availability and job progress each need separate evidence.

### Acceptance record

Use non-sensitive test material. Record only normalized results and versions. A local device name, a reported signal and an active desktop are different observations.

| Test | Useful evidence | Stop or report unknown when |
| --- | --- | --- |
| Pi OS and bridge | OS family, kernel version, detected bridge driver and video device presence | Driver is missing or the detected device could be an unrelated camera |
| Signal | On a bench source, compare a known pattern and a missing source. Record a measured mode only if the driver supports it. | The only evidence is a device node or an old report |
| Primary display | Compare resolution, refresh rate, HDR and variable refresh against H1 | A display mode changes, the desktop moves or the target is ambiguous |
| Startup | Observe a later, separately planned startup and note the first stage visible on the spare output | No firmware picture appears. Never trigger a restart for this test. |
| Transport | Query locally and through a separate authorized client. Check the age of each response. | The client, SSH session or Wi-Fi is unavailable. Describe the lost path only. |
| Failure cases | Feed stale or missing observations into the simulator while keeping the bench untouched | A stale sample is reported as current, or HDMI alone is used to infer OS or job state |

The MCP response is limited to the evidence the selected probe implements. A manual video check does not give the agent access to frames. Keep footage, screenshots, EDID contents, raw logs, serial numbers and network addresses out of shared test reports.

### Power and optional sensors

Use the Pi 4B planning limits of 3,000 mA total and 1,200 mA combined downstream USB as two separate constraints. For example, assumed loads of 1,800 mA for the Pi, 550 mA for the bridge and 800 mA for USB total **3,150 mA**. This example fails the total limit even though the USB load is below its own limit. These inputs are hypothetical. Measure peak load, voltage margin and temperature on the actual hardware. Budget the integrated kit separately.

- **B1 or B4.** An optional intake probe measures air near the case. A missing probe leaves the temperature unknown. Use either a direct USB lead or the hub path.
- **B2 and B3.** A powered hub is a separate design decision. Confirm its upstream connector, selected power mode, ratings and reverse-current protection before using any external supply.
- **B5.** The C790 occupies the Pi camera connector. A wired UVC camera could observe a case indicator only on demand. Check cable reach, close focus and privacy framing first. Require an opaque cover, no audio, no recording and a normally-off power cutoff independent of the hub. Keep the camera unplugged for the current bench.
- **Network and power loss.** Local SSH can work through a private LAN during an ISP outage if both endpoints and Wi-Fi stay powered. A remote client outside that LAN may lose access. During a long power outage there may be no fresh evidence at all. Backup power and cellular connectivity are optional infrastructure.

A useful test report gives the route, board revision, software versions, test mode, observation, age and uncertainty. Do not attach a real desktop or an unfiltered device report.

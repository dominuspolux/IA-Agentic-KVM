"""Pollux Sentinel. Run as a script with python3 -I -B. No hardware by default."""
import argparse
import json
import math
from pathlib import Path
import sys
import time

if not __package__:
    # Isolated mode omits the script directory. Import only sibling project files.
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    import probes
    from protocol import serve
else:
    from . import probes
    from .protocol import serve

TTL = 30
DEMO = {
    "signal": ("signal", "timings_detected"),
    "no-signal": ("no_signal", "no_signal"),
    "unknown": ("unknown", "not_configured"),
    "expired": ("signal", "timings_detected"),
}
REASONS = ("timings_detected", "not_configured", "utility_missing",
           "permission_denied", "timeout", "no_signal", "unsupported",
           "unavailable", "invalid_response")


def clean(raw):
    """Project onto a fixed vocabulary. Never forward paths, logs or device strings."""
    reason = raw.get("hdmi_reason")
    expected = {"timings_detected": "signal", "no_signal": "no_signal"}.get(reason, "unknown")
    if reason not in REASONS or raw.get("hdmi") != expected:
        reason, expected = "invalid_response", "unknown"
    temp = raw.get("soc_temp_c")
    wifi = raw.get("wifi")
    uptime = raw.get("uptime_s")
    return {
        "hdmi": expected, "hdmi_reason": reason,
        "soc_temp_c": (round(temp, 1) if type(temp) in (int, float)
                       and -40 <= temp <= 150 and math.isfinite(temp) else None),
        "wifi": wifi if wifi in ("up", "down") else "unknown",
        "uptime_s": uptime if type(uptime) is int and 0 <= uptime <= 2**53 - 1 else None,
    }


def read(mode, scenario, device):
    observed = int(time.time())
    start = time.monotonic()
    if mode == "demo":
        hdmi, reason = DEMO[scenario]
        if scenario == "expired":
            observed -= TTL
            start -= TTL
        values = clean(dict(hdmi=hdmi, hdmi_reason=reason, soc_temp_c=46.5,
                            wifi="up", uptime_s=3600))
    elif mode == "pi":
        values = clean(probes.sample(device))
    else:
        raise ValueError("Invalid mode")
    age = max(0, int(time.monotonic() - start), int(time.time()) - observed)
    if age >= TTL:
        values = clean({"hdmi": "unknown", "hdmi_reason": "unavailable"})
    return {
        "schema": 1, "mode": mode, "observed_at_s": observed,
        "expires_at_s": observed + TTL, "age_seconds": age, "fresh": age < TTL,
        **values,
        "windows": "unknown", "extension": "unknown", "render": "unknown",
    }


def diagnose(status):
    if not status["fresh"]:
        result = ("expired", "Discard this sample and request a new one.")
    elif status["hdmi"] == "signal":
        result = ("timings_present", "Input timings detected. Verify the PC with separate evidence.")
    elif status["hdmi"] == "no_signal":
        result = ("no_input_signal", "Check the dedicated GPU output and cable. PC power is unknown.")
    else:
        result = ("inconclusive", "Check the input node, driver and read permissions on the Pi.")
    return dict(status, finding=result[0], next_step=result[1])


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mode", choices=("demo", "pi"), default="demo")
    parser.add_argument("--scenario", choices=tuple(DEMO), help="Demo fixtures only")
    parser.add_argument("--video-device", metavar="NODE", help="Pi only, optional V4L2 input")
    parser.add_argument("--check", action="store_true", help="Print a single local diagnosis and exit")
    args = parser.parse_args()
    if args.mode == "pi" and args.scenario is not None:
        parser.error("Scenarios require demo mode.")
    if args.video_device is not None and (args.mode != "pi" or not probes.valid_device(args.video_device)):
        parser.error("Select a supported V4L2 device in Pi mode.")

    def query(name):
        status = read(args.mode, args.scenario or "signal", args.video_device)
        return diagnose(status) if name == "pollux_diagnose" else status

    if args.check:
        print(json.dumps(query("pollux_diagnose"), sort_keys=True, indent=2))
    else:
        serve(sys.stdin.buffer, sys.stdout.buffer, query, args.mode)


if __name__ == "__main__":
    try:
        main()
    except (BrokenPipeError, KeyboardInterrupt):
        pass

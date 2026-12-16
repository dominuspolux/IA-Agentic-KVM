"""Read-only local observations for IA Agentic KVM. Importing runs no probes."""

import os
import re
import stat
import subprocess
import sys
from typing import Optional


_THERMAL = "/sys/class/thermal/thermal_zone0"
_WIFI = "/sys/class/net/wlan0/operstate"
_UPTIME = "/proc/uptime"
_V4L2 = "/usr/bin/v4l2-ctl"
_DEVICE = re.compile(r"/dev/(?:video|v4l-subdev)(?:0|[1-9][0-9]{0,2})")
_FAILURE = re.compile(rb"VIDIOC_(?:SUBDEV_)?QUERY_DV_TIMINGS: failed: (.+)")


def valid_device(value) -> bool:
    """Only accept a canonical, explicitly selected V4L2 node name."""
    return isinstance(value, str) and _DEVICE.fullmatch(value) is not None


def _read(path: str) -> str:
    """Read a short kernel attribute or return an empty value on failure."""
    try:
        with open(path, "rb", buffering=0) as stream:
            raw = stream.read(129)
        return raw.decode("ascii").strip() if len(raw) <= 128 else ""
    except (OSError, UnicodeError):
        return ""


def _temperature() -> Optional[float]:
    # A different thermal zone may describe an unrelated peripheral.
    if _read(_THERMAL + "/type") not in {"cpu-thermal", "soc-thermal"}:
        return None
    raw = _read(_THERMAL + "/temp")
    if not re.fullmatch(r"-?[0-9]{1,6}", raw):
        return None
    millidegrees = int(raw)
    return millidegrees / 1000 if -40000 <= millidegrees <= 125000 else None


def _uptime() -> Optional[int]:
    # The second value counts idle time across all CPUs.
    match = re.fullmatch(r"([0-9]{1,12})(?:\.[0-9]+)?[ \t]+[0-9]+(?:\.[0-9]+)?", _read(_UPTIME))
    return int(match[1]) if match else None


def _timings(code: int, stdout: bytes, stderr: bytes) -> tuple[str, str]:
    """Interpret only the C-locale diagnostics of the requested ioctl."""
    if len(stdout) + len(stderr) > 8192:
        return "unknown", "invalid_response"
    lines = [line.strip() for line in (stdout + b"\n" + stderr).splitlines()]
    failures = [line for line in lines if b": failed:" in line]
    if code < 0:
        return "unknown", "unavailable"
    if code:
        if any(line.endswith((b": Permission denied", b": Operation not permitted")) for line in lines):
            return "unknown", "permission_denied"
        match = _FAILURE.fullmatch(failures[0]) if len(failures) == 1 else None
        if match:
            # ENOLINK alone means no signal. ENOLCK can mean an unstable input.
            # https://docs.kernel.org/userspace-api/media/v4l/vidioc-query-dv-timings.html
            if match[1] in (b"Link has been severed", b"ENOLINK"):
                # Reject contradictory timings rather than inferring a lost link.
                if any(re.match(rb"(?:Active (?:width|height)|Pixelclock):\s*[1-9]", line)
                       for line in lines):
                    return "unknown", "invalid_response"
                return "no_signal", "no_signal"
            if match[1] in (b"No data available", b"Inappropriate ioctl for device",
                            b"Operation not supported", b"Numerical result out of range"):
                return "unknown", "unsupported"
        return "unknown", "unavailable"

    # Some v4l2-ctl versions print zeroed timings after an ioctl error.
    if failures or stderr.strip():
        return "unknown", "invalid_response"
    for label, pattern in (
        (b"Active width:", rb"[1-9][0-9]{0,4}"),
        (b"Active height:", rb"[1-9][0-9]{0,4}"),
        (b"Pixelclock:", rb"[1-9][0-9]{0,11} Hz(?: \([0-9]+(?:\.[0-9]+)? (?:frames|fields) per second\))?"),
    ):
        values = [line[len(label):].strip() for line in lines if line.startswith(label)]
        if len(values) != 1 or not re.fullmatch(pattern, values[0]):
            return "unknown", "invalid_response"
    return "signal", "timings_detected"


def _hdmi(device: Optional[str]) -> tuple[str, str]:
    if device is None:
        return "unknown", "not_configured"
    if not valid_device(device):
        return "unknown", "unavailable"
    try:
        # Reject links, regular files and pipes, even with a valid node name.
        if not stat.S_ISCHR(os.lstat(device).st_mode):
            return "unknown", "unavailable"
    except PermissionError:
        return "unknown", "permission_denied"
    except OSError:
        return "unknown", "unavailable"
    try:
        result = subprocess.run(
            [_V4L2, "--device", device, "--query-dv-timings"],
            shell=False, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=2, env={"LC_ALL": "C"}, check=False,
        )
    except subprocess.TimeoutExpired:
        return "unknown", "timeout"
    except FileNotFoundError:
        return "unknown", "utility_missing"
    except PermissionError:
        return "unknown", "permission_denied"
    except OSError:
        return "unknown", "unavailable"
    return _timings(result.returncode, result.stdout, result.stderr)


def sample(video_device: Optional[str] = None) -> dict:
    """Return a minimal Pi snapshot. Wi-Fi means local wlan0 state only."""
    if sys.platform != "linux":
        return {
            "hdmi": "unknown",
            "hdmi_reason": "not_configured" if video_device is None else "unsupported",
            "soc_temp_c": None, "wifi": "unknown", "uptime_s": None,
        }
    hdmi, reason = _hdmi(video_device)
    link = _read(_WIFI)
    return {
        "hdmi": hdmi,
        "hdmi_reason": reason,
        "soc_temp_c": _temperature(),
        "wifi": link if link in ("up", "down") else "unknown",
        "uptime_s": _uptime(),
    }

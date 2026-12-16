"""All OS reads, device checks and process launches use synthetic fixtures."""

import io
import stat
import subprocess
import sys
from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pi import probes


_DEVICE = "/dev/v4l-subdev3"
_TYPE = "/sys/class/thermal/thermal_zone0/type"
_TEMP = "/sys/class/thermal/thermal_zone0/temp"
_WIFI = "/sys/class/net/wlan0/operstate"
_UPTIME = "/proc/uptime"
_GOOD = (
    b"\tActive width: 1920\n\tActive height: 1080\n\tTotal width: 2200\n"
    b"\tTotal height: 1125\n\tPixelclock: 148500000 Hz (60.00 frames per second)\n"
)
_ERROR = b"VIDIOC_QUERY_DV_TIMINGS: failed: "


class ProbesTest(unittest.TestCase):
    def setUp(self):
        self.files = {_TYPE: b"cpu-thermal\n", _TEMP: b"43625\n",
                      _WIFI: b"up\n", _UPTIME: b"123.92 321.15\n"}
        self.lstat = Mock(return_value=SimpleNamespace(st_mode=stat.S_IFCHR))
        self.run = Mock(return_value=subprocess.CompletedProcess([], 0, _GOOD, b""))
        for stub in (
            patch.object(probes, "sys", SimpleNamespace(platform="linux")),
            patch.object(probes, "os", SimpleNamespace(lstat=self.lstat)),
            patch.object(probes, "open", self.fake_open, create=True),
            patch.object(probes.subprocess, "run", self.run),
        ):
            stub.start()
            self.addCleanup(stub.stop)

    def fake_open(self, path, mode, buffering):
        self.assertEqual((mode, buffering), ("rb", 0))
        self.assertIn(path, self.files)
        data = self.files[path]
        if isinstance(data, Exception):
            raise data
        stream = io.BytesIO(data)
        read = stream.read

        def bounded_read(size):
            self.assertTrue(0 < size <= 129)
            return read(size)

        stream.read = bounded_read
        return stream

    def test_local_only_default(self):
        self.assertEqual(probes.sample(), {
            "hdmi": "unknown", "hdmi_reason": "not_configured",
            "wifi": "up", "soc_temp_c": 43.625, "uptime_s": 123,
        })
        self.lstat.assert_not_called()
        self.run.assert_not_called()

    def test_platform_guard(self):
        probes.sys.platform = "win32"
        self.files.clear()
        self.assertEqual(probes.sample(_DEVICE), {
            "hdmi": "unknown", "hdmi_reason": "unsupported",
            "wifi": "unknown", "soc_temp_c": None, "uptime_s": None,
        })
        self.lstat.assert_not_called()
        self.run.assert_not_called()

    def test_invalid_paths_never_reach_os(self):
        for value in (None, False, 0, b"/dev/video1", "", "/dev/video",
                      "/dev/video00", "/dev/video1\n", "/dev/video١", "/dev/video0/../video1",
                      "video0", "/dev/v4l-subdev-1", "/dev/video1 --all", "/dev/video12\0"):
            with self.subTest(value=value):
                self.assertFalse(probes.valid_device(value))
                self.assertEqual(probes.sample(value)["hdmi"], "unknown")
        self.lstat.assert_not_called()
        self.run.assert_not_called()

    def test_query_only_with_private_child_environment(self):
        for device in (_DEVICE, "/dev/video0", "/dev/video12"):
            self.assertTrue(probes.valid_device(device))
            result = probes.sample(device)
            self.assertEqual((result["hdmi"], result["hdmi_reason"]),
                             ("signal", "timings_detected"))
            self.run.assert_called_once_with(
                ["/usr/bin/v4l2-ctl", "--device", device, "--query-dv-timings"],
                stdin=subprocess.DEVNULL, shell=False, timeout=2,
                capture_output=True, check=False, env={"LC_ALL": "C"},
            )
            self.run.reset_mock()

    def test_links_and_missing_devices(self):
        for mode in (stat.S_IFREG, stat.S_IFLNK, stat.S_IFIFO):
            self.lstat.return_value = SimpleNamespace(st_mode=mode)
            self.assertEqual(probes.sample(_DEVICE)["hdmi_reason"], "unavailable")
        self.lstat.side_effect = FileNotFoundError()
        self.assertEqual(probes.sample(_DEVICE)["hdmi_reason"], "unavailable")
        self.lstat.side_effect = PermissionError()
        self.assertEqual(probes.sample(_DEVICE)["hdmi_reason"], "permission_denied")
        self.run.assert_not_called()

    def test_only_explicit_link_failure_means_no_signal(self):
        for stdout, stderr in (
            (_ERROR + b"Link has been severed\n\tActive width: 0\n", b""),
            (b"", b"VIDIOC_SUBDEV_QUERY_DV_TIMINGS: failed: ENOLINK\n"),
        ):
            self.run.return_value = subprocess.CompletedProcess([], 255, stdout, stderr)
            result = probes.sample(_DEVICE)
            self.assertEqual((result["hdmi"], result["hdmi_reason"]),
                             ("no_signal", "no_signal"))

    def test_ambiguous_failures_preserve_unknown(self):
        for diagnostic, reason in (
            (b"No signal", "unavailable"),
            (b"VIDIOC_QUERYCAP: failed: Link has been severed", "unavailable"),
            (_ERROR + b"Link has been severed", "invalid_response"),
            (_ERROR + b"No locks available", "unavailable"),
            (_ERROR + b"No data available", "unsupported"),
            (_ERROR + b"Inappropriate ioctl for device", "unsupported"),
            (_ERROR + b"Numerical result out of range", "unsupported"),
            (b"Failed to open device: Permission denied", "permission_denied"),
        ):
            with self.subTest(diagnostic=diagnostic):
                self.run.return_value = subprocess.CompletedProcess([], 1, _GOOD, diagnostic)
                result = probes.sample(_DEVICE)
                self.assertEqual((result["hdmi"], result["hdmi_reason"]), ("unknown", reason))

    def test_bad_success_output_and_stderr_are_not_forwarded(self):
        for stdout, stderr in (
            (b"", b""), (b"1920x1080", b""),
            (_GOOD.replace(b"1920", b"0"), b""),
            (_GOOD.replace(b"1080", b"-1"), b""),
            (_GOOD.replace(b"148500000", b"0"), b""),
            (_GOOD.replace(b"60.00", b".."), b""),
            (_GOOD + _GOOD, b""), (_GOOD + b"X" * 8193, b""),
            (_GOOD + _ERROR + b"ENOLINK", b""),
            (_GOOD, b"synthetic device metadata"),
        ):
            self.run.return_value = subprocess.CompletedProcess([], 0, stdout, stderr)
            self.assertEqual(probes.sample(_DEVICE), {
                "hdmi": "unknown", "hdmi_reason": "invalid_response",
                "wifi": "up", "soc_temp_c": 43.625, "uptime_s": 123,
            })

    def test_no_retry_or_error_disclosure(self):
        for failure, reason in (
            (subprocess.TimeoutExpired("synthetic", 2), "timeout"),
            (FileNotFoundError("synthetic"), "utility_missing"),
            (PermissionError("synthetic"), "permission_denied"),
            (OSError("synthetic"), "unavailable"),
        ):
            self.run.side_effect = failure
            result = probes.sample(_DEVICE)
            self.assertEqual((result["hdmi"], result["hdmi_reason"]), ("unknown", reason))
            self.assertNotIn("synthetic", str(result))
            self.run.assert_called_once()
            self.run.reset_mock()

    def test_local_telemetry_is_independent(self):
        self.files[_WIFI] = b"down\n"
        self.files[_UPTIME] = b"0.99 0.10\n"
        self.files[_TYPE] = b"unrelated-peripheral\n"
        snapshot = probes.sample()
        self.assertIsNone(snapshot["soc_temp_c"])
        self.assertEqual(snapshot["wifi"], "down")
        self.assertEqual(snapshot["uptime_s"], 0)

    def test_missing_or_malformed_telemetry(self):
        for bad in (b"1234567", b"\xff", b"NaN", b"-90000",
                    b" " * 129 + b"up", b"", PermissionError(), FileNotFoundError()):
            self.files.update({_WIFI: bad, _TEMP: bad, _UPTIME: bad})
            snapshot = probes.sample(_DEVICE)
            self.assertEqual(snapshot["wifi"], "unknown")
            self.assertIsNone(snapshot["soc_temp_c"])
            self.assertIsNone(snapshot["uptime_s"])
            self.assertEqual(snapshot["hdmi"], "signal")


if __name__ == "__main__":
    unittest.main()

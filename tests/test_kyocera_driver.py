"""Safety checks for the optional, user-local MA4000x driver setup."""

import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kyocera_driver  # noqa: E402


class KyoceraDriverTests(unittest.TestCase):
    def test_usb_detection_requires_exact_vendor_and_product(self):
        with tempfile.TemporaryDirectory() as temporary:
            devices = Path(temporary)
            other = devices / "1-1"
            other.mkdir()
            (other / "idVendor").write_text("0482\n", encoding="ascii")
            (other / "idProduct").write_text("0de1\n", encoding="ascii")
            self.assertFalse(kyocera_driver.usb_device_present(devices))

            matching = devices / "1-2"
            matching.mkdir()
            (matching / "idVendor").write_text("0482\n", encoding="ascii")
            (matching / "idProduct").write_text("0de0\n", encoding="ascii")
            self.assertTrue(kyocera_driver.usb_device_present(devices))

    def test_unverified_archive_does_not_create_driver_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / "driver"
            with self.assertRaises(kyocera_driver.KyoceraDriverError):
                kyocera_driver.install_verified_archive(b"not an official driver", destination)
            self.assertFalse(destination.exists())

    def test_missing_installation_does_not_override_sane(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertIsNone(kyocera_driver.sane_environment(Path(temporary)))

    def test_runtime_check_keeps_missing_library_reason(self):
        with mock.patch.object(kyocera_driver, "sane_environment", return_value={}), mock.patch.object(
            kyocera_driver.subprocess, "run", return_value=SimpleNamespace(
                returncode=1, stderr=b'OSError: libtiff.so.5: cannot open shared object file\n'
            )
        ):
            with self.assertRaisesRegex(kyocera_driver.KyoceraDriverError, "libtiff.so.5"):
                kyocera_driver.check_runtime(Path("driver"))

    def test_runtime_check_loads_selected_backend_without_opening_usb(self):
        env = {"LD_LIBRARY_PATH": "private-lib", "SANE_CONFIG_DIR": "private-config"}
        with mock.patch.object(kyocera_driver, "sane_environment", return_value=env), mock.patch.object(
            kyocera_driver.subprocess, "run", return_value=SimpleNamespace(returncode=0)
        ) as run:
            kyocera_driver.check_runtime(Path("driver"))
        self.assertTrue(run.call_args.args[0][-1].endswith("libsane-kyocera_wc3_usb.so.1"))
        self.assertEqual(run.call_args.kwargs["env"], env)
        self.assertNotIn("scanimage", run.call_args.args[0])

    def test_access_check_reports_exact_kyocera_node_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            base = Path(temporary)
            device = base / "sys/1-1"
            device.mkdir(parents=True)
            for name, value in {"idVendor":"0482", "idProduct":"0de0",
                                "busnum":"1", "devnum":"7"}.items():
                (device / name).write_text(value)
            usb = base / "dev/001"
            usb.mkdir(parents=True)
            (usb / "007").touch()
            with mock.patch.object(kyocera_driver.os, "access", return_value=False):
                self.assertIn("007", kyocera_driver.usb_access_error(base / "sys", base / "dev"))
                (device / "idProduct").write_text("0de1")
                self.assertEqual(kyocera_driver.usb_access_error(base / "sys", base / "dev"), "")


if __name__ == "__main__":
    unittest.main()

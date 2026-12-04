"""MA4000x connection recovery without changing another scanner's path."""
import subprocess
import unittest
from types import SimpleNamespace
from unittest import mock
import naps3


class KyoceraConnectionTests(unittest.TestCase):
    device = "kyocera_wc3_usb:libusb:001:007"
    listing = f"device `{device}' is a Kyocera ECOSYS MA4000x multi-function peripheral\n".encode()
    options = b"  --source Flatbed|ADF|ADF Duplex [Flatbed]\n"

    def setUp(self):
        def patch(target, name, **kwargs):
            item = mock.patch.object(target, name, **kwargs)
            result = item.start()
            self.addCleanup(item.stop)
            return result
        patch(naps3, "IS_WINDOWS", new=False)
        self.proxy = patch(naps3, "discover_loopback_escl_scanners", return_value=[])
        patch(naps3, "epson_usb_present", return_value=False)
        patch(naps3, "list_system_sane_devices", return_value="")
        self.fallback = patch(naps3, "list_backend_devices", return_value="")
        self.log = patch(naps3, "append_scan_log")
        self.sleep = patch(naps3.time, "sleep")
        patch(naps3.kyocera_driver, "usb_device_present", return_value=True)
        patch(naps3.kyocera_driver, "is_installed", return_value=True)
        patch(naps3.kyocera_driver, "sane_environment", return_value={"LC_ALL": "C"})
        self.runtime = patch(naps3.kyocera_driver, "check_runtime")
        self.access = patch(naps3.kyocera_driver, "usb_access_error", return_value="")
        self.run = patch(naps3.subprocess, "run", side_effect=[
            SimpleNamespace(returncode=0, stdout=self.listing),
            SimpleNamespace(returncode=0, stdout=self.options),
        ])

    def test_slow_kyocera_has_separate_bounded_connection_timeouts(self):
        profiles = naps3.discover_usb_scanners()
        self.assertEqual(profiles[0]["device_id"], self.device)
        self.assertEqual(self.run.call_args_list[0].kwargs["timeout"], 25)
        self.assertEqual(self.run.call_args_list[1].kwargs["timeout"], 30)
        self.runtime.assert_called_once()

    def test_other_proxy_does_not_hide_private_kyocera(self):
        self.proxy.return_value = [(
            "http://127.0.0.1:60000/eSCL",
            b"<ScannerCapabilities><MakeAndModel>HP M428</MakeAndModel></ScannerCapabilities>",
        )]
        profiles = naps3.discover_usb_scanners()
        self.assertEqual(len(profiles), 2)
        self.assertEqual(profiles[0]["backend"], "airscan")
        self.assertEqual(profiles[1]["device_id"], self.device)
        self.fallback.assert_not_called()

    def test_same_kyocera_proxy_keeps_working_escl_connection(self):
        self.proxy.return_value = [(
            "http://127.0.0.1:60000/eSCL",
            b"<ScannerCapabilities><MakeAndModel>Kyocera MA4000x</MakeAndModel></ScannerCapabilities>",
        )]
        with mock.patch.object(naps3, "list_system_sane_devices", return_value=self.listing.decode()):
            profiles = naps3.discover_usb_scanners()
        self.assertEqual(len(profiles), 1)
        self.assertEqual(profiles[0]["backend"], "airscan")
        self.run.assert_not_called()

    def test_busy_open_retries_same_device_once(self):
        self.run.side_effect = [
            SimpleNamespace(returncode=0, stdout=self.listing),
            SimpleNamespace(returncode=1, stdout=b"Device busy"),
            SimpleNamespace(returncode=0, stdout=self.options),
        ]
        self.assertEqual(naps3.discover_usb_scanners()[0]["device_id"], self.device)
        self.assertEqual(self.run.call_args_list[1].args[0], self.run.call_args_list[2].args[0])
        self.sleep.assert_called_once_with(2.0)

    def test_system_and_private_listings_do_not_open_same_usb_twice(self):
        with mock.patch.object(naps3, "list_system_sane_devices", return_value=self.listing.decode()):
            profiles = naps3.discover_usb_scanners()
        self.assertEqual(len(profiles), 1)
        self.assertEqual(self.run.call_count, 2)

    def test_open_timeout_is_reported_instead_of_silently_ignoring_scanner(self):
        stage = b"[kyocera_libusb] kyocera_usb_read_bulk: trying to read 6 bytes\n"
        self.run.side_effect = [
            SimpleNamespace(returncode=0, stdout=self.listing),
            subprocess.TimeoutExpired(["scanimage", "-d", self.device], 30, output=stage),
        ]
        with self.assertRaisesRegex(naps3.Naps3Error, "не завершила"):
            naps3.discover_usb_scanners()
        logs = "\n".join(call.args[0] for call in self.log.call_args_list)
        self.assertIn("trying to read 6 bytes", logs)
        self.assertIn(self.device, logs)
        self.assertEqual(self.run.call_count, 2)
        self.sleep.assert_not_called()

    def test_warning_about_other_interface_does_not_reject_successful_open(self):
        self.run.side_effect = [
            SimpleNamespace(returncode=0, stdout=self.listing),
            SimpleNamespace(returncode=0, stdout=(
                b"[kyocera_libusb] libusb complained: Resource busy\n" + self.options
            )),
        ]
        profile = naps3.discover_usb_scanners()[0]
        self.assertEqual(profile["device_id"], self.device)
        self.sleep.assert_not_called()

    def test_stalled_kyocera_session_is_reported_before_search_returns(self):
        stage = (
            b"[kyocera_wc3_usb_devcmd] dev_ctl_req_connection() : INFO : request connection OK!\n"
            b"[kyocera_wc3_usb_devcmd] dev_dat_req_user_logon() : fd == 0\n"
            b"[kyocera_libusb] kyocera_usb_read_bulk: trying to read 6 bytes\n"
        )
        self.run.side_effect = [
            SimpleNamespace(returncode=0, stdout=self.listing),
            subprocess.TimeoutExpired(["scanimage", "-d", self.device], 30, output=stage),
        ]
        with self.assertRaisesRegex(naps3.Naps3Error, "при открытии сеанса сканирования"):
            naps3.discover_usb_scanners()
        self.assertEqual(self.run.call_count, 2)
        self.sleep.assert_not_called()

    def test_library_error_survives_discovery(self):
        self.runtime.side_effect = naps3.kyocera_driver.KyoceraDriverError("libtiff.so.5 missing")
        with self.assertRaisesRegex(naps3.Naps3Error, "libtiff.so.5"):
            naps3.discover_usb_scanners()
        self.run.assert_not_called()

    def test_permission_failure_does_not_probe_inaccessible_device(self):
        self.access.return_value = "Нет доступа к USB Kyocera"
        with self.assertRaisesRegex(naps3.Naps3Error, "Нет доступа"):
            naps3.discover_usb_scanners()
        self.run.assert_not_called()


class SaneOptionQueryTests(unittest.TestCase):
    def test_kyocera_diagnostics_are_limited_to_probe_child(self):
        env = {"LC_ALL": "C", "LD_LIBRARY_PATH": "private-libraries"}
        with mock.patch.object(naps3, "local_sane_backend_environment", return_value=env), \
             mock.patch.object(naps3.subprocess, "run", return_value=SimpleNamespace(
                 returncode=0, stdout=b"--source Flatbed|ADF [Flatbed]\n"
             )) as run:
            naps3.query_sane_options(KyoceraConnectionTests.device, 30)
        self.assertNotIn("SANE_DEBUG_KYOCERA_LIBUSB", env)
        self.assertEqual(run.call_args.kwargs["env"]["SANE_DEBUG_KYOCERA_LIBUSB"], "5")
        self.assertEqual(run.call_args.kwargs["env"]["LD_LIBRARY_PATH"], "private-libraries")
        self.assertEqual(run.call_args.args[0], [
            "scanimage", "-d", KyoceraConnectionTests.device, "--help"
        ])

    def test_other_backends_keep_their_environment_and_timeout(self):
        env = {"LC_ALL": "C", "SANE_CONFIG_DIR": "canon-config"}
        with mock.patch.object(naps3, "local_sane_backend_environment", return_value=env), \
             mock.patch.object(naps3.subprocess, "run", return_value=SimpleNamespace(
                 returncode=0, stdout=b"--source Flatbed [Flatbed]\n"
             )) as run:
            naps3.query_sane_options("pixma:04A92737_office", 5)
        self.assertEqual(run.call_args.kwargs["env"], env)
        self.assertEqual(run.call_args.kwargs["timeout"], 5)

    def test_kyocera_timeout_preserves_separate_stderr_and_exception(self):
        failure = subprocess.TimeoutExpired("scanimage", 8, output=b"options\n",
                                             stderr=b"read_bulk: trying to read 6 bytes\n")
        with mock.patch.object(naps3, "local_sane_backend_environment", return_value={}), \
             mock.patch.object(naps3.subprocess, "run", side_effect=failure), \
             mock.patch.object(naps3, "append_scan_log") as log:
            with self.assertRaises(subprocess.TimeoutExpired) as raised:
                naps3.query_sane_options(KyoceraConnectionTests.device, 8)
        self.assertIs(raised.exception, failure)
        self.assertIn("trying to read 6 bytes", log.call_args.args[0])

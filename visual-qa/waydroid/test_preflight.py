import contextlib
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import preflight


class WaydroidPreflightTests(unittest.TestCase):
    def test_config_distinguishes_disabled_missing_and_module(self):
        cfg = preflight.parse_config(
            b"CONFIG_MEMFD_CREATE=y\n# CONFIG_ASHMEM is not set\n"
            b"CONFIG_ANDROID_BINDER_IPC=m\n# CONFIG_ANDROID_BINDERFS is not set\n"
            b"CONFIG_VETH=y\nCONFIG_BRIDGE=m\n"
        )
        groups = preflight.inspect_config(cfg)["groups"]
        self.assertEqual(groups["binder_driver"]["status"], "CONFIG_OK")
        self.assertEqual(groups["binderfs"]["status"], "CONFIG_MISSING")
        self.assertEqual(groups["shared_memory"]["status"], "CONFIG_OK")
        self.assertEqual(groups["network_primitives"]["status"], "UNKNOWN")
        self.assertEqual(groups["network_primitives"]["values"]["CONFIG_BRIDGE"], "m")

    def test_rust_binder_is_reported_without_claiming_abi(self):
        cfg = preflight.parse_config(
            b"# CONFIG_ANDROID_BINDER_IPC is not set\nCONFIG_ANDROID_BINDER_IPC_RUST=y\n"
        )
        row = preflight.inspect_config(cfg)["groups"]["binder_driver"]
        self.assertEqual(row["status"], "CONFIG_OK")
        self.assertEqual(row["values"]["CONFIG_ANDROID_BINDER_IPC"], "n")

    def test_duplicate_and_non_config_rejected(self):
        for data in (b"not a config\n", b"CONFIG_VETH=y\n# CONFIG_VETH is not set\n"):
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    preflight.parse_config(data)

    def test_regular_file_is_not_a_character_node(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "renderD128"
            path.touch()
            self.assertFalse(preflight.char_device(path))
            self.assertFalse(preflight.char_device(path.parent / "mali0"))

    def test_offline_validates_identity_and_does_not_inspect_runtime(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config"
            data = b"CONFIG_MEMFD_CREATE=y\n"
            path.write_bytes(data)
            out = io.StringIO()
            with patch.object(preflight, "inspect_runtime") as runtime, contextlib.redirect_stdout(out):
                self.assertEqual(preflight.run(
                    ["--config", str(path), "--expect-config-sha256", hashlib.sha256(data).hexdigest()]
                ), 0)
            runtime.assert_not_called()
            result = json.loads(out.getvalue())
            self.assertEqual(result["config"]["identity"], "MATCH")
            self.assertIsNone(result["runtime"])
            self.assertEqual(result["waydroid_ready"], "NOT_TESTED")

    def test_wrong_sha_fails_before_report(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "config"
            path.write_text("CONFIG_MEMFD_CREATE=y\n")
            with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as exc:
                    preflight.run(["--config", str(path), "--expect-config-sha256", "0" * 64])
            self.assertEqual(exc.exception.code, 2)
            self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()

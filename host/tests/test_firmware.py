"""Checks the dongle firmware against the host, with no board.

firmware/heystella/protocol.h is plain C++, so it compiles on a computer. These
tests build it, run its own tests, compare its token timing with the host's,
and then let the host talk to it over a pseudo-terminal as if it were a dongle.
They skip themselves when there is no C++ compiler.
"""

import os
import queue
import shutil
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path

from heystella.backends import token_timeline
from heystella.engine import DOWN, FIRE, LEFT, RIGHT

FIRMWARE = Path(__file__).resolve().parents[2] / "firmware"
SOURCE = FIRMWARE / "test" / "test_protocol.cpp"
COMPILER = shutil.which("c++") or shutil.which("g++") or shutil.which("clang++")

try:
    import serial  # noqa: F401
except ImportError:
    serial = None


_built = {}


def firmware_binary() -> str:
    """Compile the firmware test program once and reuse it."""
    if "binary" not in _built:
        folder = tempfile.TemporaryDirectory()
        binary = str(Path(folder.name) / "test_protocol")
        subprocess.run(
            [COMPILER, "-std=c++11", "-Wall", "-Wextra", "-Werror", "-I", str(FIRMWARE / "heystella"), str(SOURCE), "-o", binary],
            check=True,
        )
        _built["folder"] = folder  # keep it alive until the tests finish
        _built["binary"] = binary
    return _built["binary"]


@unittest.skipIf(COMPILER is None, "no C++ compiler")
@unittest.skipIf(not SOURCE.is_file(), "firmware source is not here")
class FirmwareTest(unittest.TestCase):
    def test_firmware_own_tests_pass(self):
        result = subprocess.run([firmware_binary()], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_token_timing_is_the_same_as_the_host(self):
        dumped = subprocess.run([firmware_binary(), "--dump"], capture_output=True, text=True, check=True).stdout
        ours = "".join(f"{token} {at} {mask}\n" for token in range(256) for at, mask in token_timeline(token))
        self.assertEqual(dumped, ours)


@unittest.skipIf(COMPILER is None, "no C++ compiler")
@unittest.skipIf(not SOURCE.is_file(), "firmware source is not here")
@unittest.skipIf(serial is None, "pyserial is not installed")
@unittest.skipIf(not hasattr(os, "openpty"), "needs a pseudo-terminal")
class HostTalksToFirmwareTest(unittest.TestCase):
    """The firmware logic runs as a program and the host drives it like a real dongle."""

    def setUp(self):
        self.master, slave = os.openpty()
        self.device = os.ttyname(slave)
        # Open our end first. That puts the terminal in raw mode before the
        # dongle says anything, so nothing is echoed back at it.
        from heystella.backends import SerialBackend

        self.backend = SerialBackend(self.device)
        self.dongle = subprocess.Popen([firmware_binary(), "--serve"], stdin=self.master, stdout=self.master, stderr=subprocess.PIPE, text=True)
        self.pins: queue.Queue = queue.Queue()
        threading.Thread(target=self._watch_pins, daemon=True).start()

    def _watch_pins(self):
        for line in self.dongle.stderr:
            self.pins.put(int(line.split()[1], 16))

    def tearDown(self):
        self.dongle.kill()
        self.dongle.wait()
        self.dongle.stderr.close()
        self.backend.port.close()
        os.close(self.master)

    def next_pins(self) -> int:
        return self.pins.get(timeout=3)

    def test_joystick_state_reaches_the_pins(self):
        self.backend.set_state(LEFT | FIRE)
        self.assertEqual(self.next_pins(), LEFT | FIRE)
        self.backend.set_state(0)
        self.assertEqual(self.next_pins(), 0)

    def test_token_comes_out_as_two_halves(self):
        self.backend.send_token(0x4A)
        low = RIGHT | DOWN
        expected = [LEFT, LEFT | FIRE, LEFT, 0, low, low | FIRE, low, 0]
        self.assertEqual([self.next_pins() for _ in expected], expected)

    def test_host_hears_the_dongle_complain(self):
        self.backend._send("J99")
        deadline = time.monotonic() + 3
        while not self.backend.errors and time.monotonic() < deadline:
            self.backend.read_replies()
            time.sleep(0.02)
        self.assertEqual(self.backend.errors, ["ERR no such line"])

    def test_backend_waits_for_the_dongle_to_answer(self):
        from heystella.backends import make

        self.backend.port.close()
        backend = make(f"serial:{self.device}")
        backend.set_state(FIRE)
        self.assertEqual(self.next_pins(), FIRE)
        backend.port.close()
        self.backend.port.open()

    def test_check_dongle_presses_each_line_in_turn(self):
        from heystella.dongle import check

        self.backend.port.close()
        said = []
        self.assertTrue(check(self.device, pause=0.05, out=said.append))
        self.assertIn("Dongle says: heystella 0.1.0", said)
        self.assertEqual([self.next_pins() for _ in range(6)], [1, 2, 4, 8, 16, 0])
        self.backend.port.open()


if __name__ == "__main__":
    unittest.main()

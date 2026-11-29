import os
import unittest

try:
    import serial  # noqa: F401
except ImportError:
    serial = None

from heystella.engine import FIRE, LEFT


@unittest.skipIf(serial is None, "pyserial is not installed")
@unittest.skipIf(not hasattr(os, "openpty"), "needs a pseudo-terminal")
class SerialBackendTest(unittest.TestCase):
    """Talks to a pseudo-terminal, so no dongle is needed."""

    def setUp(self):
        from heystella.backends import SerialBackend

        self.dongle, computer = os.openpty()
        self.backend = SerialBackend(os.ttyname(computer))

    def tearDown(self):
        self.backend.port.close()
        os.close(self.dongle)

    def received(self) -> str:
        return os.read(self.dongle, 1024).decode("ascii")

    def test_state_and_token_commands(self):
        self.backend.set_state(LEFT | FIRE)
        self.assertEqual(self.received(), "J14\n")
        self.backend.send_token(0x4A)
        self.assertEqual(self.received(), "T4A\n")

    def test_repeats_a_held_state_so_the_dongle_does_not_time_out(self):
        self.backend.set_state(LEFT)
        self.received()
        self.backend.last_sent -= 2
        self.backend.idle(0)
        self.assertEqual(self.received(), "J04\n")

    def test_says_nothing_while_released(self):
        self.backend.set_state(0)
        self.received()
        self.backend.last_sent -= 2
        self.backend.idle(0)
        os.set_blocking(self.dongle, False)
        with self.assertRaises(BlockingIOError):
            os.read(self.dongle, 1024)


if __name__ == "__main__":
    unittest.main()

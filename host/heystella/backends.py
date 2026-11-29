"""Where joystick states and tokens go: the screen, an emulator, or the dongle.

Every backend has set_state(mask), send_token(token), idle(now) and close().
The mask uses the bits in engine.py: up 1, down 2, left 4, right 8, fire 16.
"""

from __future__ import annotations

import time

from .engine import DOWN, FIRE, LEFT, RIGHT, UP, lines_of


def nibble_mask(nibble: int) -> int:
    """Direction lines for one half of a token. See docs/token-spec.md."""
    mask = 0
    if nibble & 8:
        mask |= RIGHT
    if nibble & 4:
        mask |= LEFT
    if nibble & 2:
        mask |= DOWN
    if nibble & 1:
        mask |= UP
    return mask


def token_timeline(token: int) -> list[tuple[int, int]]:
    """The joystick states that send one token, as (milliseconds, mask) steps."""
    steps = []
    at = 0
    for nibble in (token >> 4, token & 0x0F):
        lines = nibble_mask(nibble)
        steps.append((at, lines))             # directions first
        steps.append((at + 5, lines | FIRE))  # then fire, the "read now" signal
        steps.append((at + 55, lines))        # fire off before the directions move
        steps.append((at + 60, 0))
        at += 110
    return steps


class PrintBackend:
    """Shows what would be sent. For trying a profile with nothing plugged in."""

    def __init__(self, out=print):
        self.out = out

    def set_state(self, mask: int) -> None:
        self.out("  joystick: " + (" + ".join(lines_of(mask)) or "released"))

    def send_token(self, token: int) -> None:
        self.out(f"  token: ${token:02X}")

    def idle(self, now: float) -> None:
        pass

    def close(self) -> None:
        pass


class RecordBackend:
    """Remembers everything it is sent. For tests."""

    def __init__(self):
        self.states: list[int] = []
        self.tokens: list[int] = []

    def set_state(self, mask: int) -> None:
        self.states.append(mask)

    def send_token(self, token: int) -> None:
        self.tokens.append(token)

    def idle(self, now: float) -> None:
        pass

    def close(self) -> None:
        pass


class KeysBackend:
    """Presses keys in whichever window has focus. Meant for the Stella emulator.

    The keys are Stella 7's defaults: arrows and Space for the left joystick,
    Y H G J and F for the right. macOS asks for Accessibility permission the
    first time.
    """

    def __init__(self, port: str = "left"):
        from pynput.keyboard import Controller, Key

        self.keyboard = Controller()
        if port == "left":
            self.keys = {UP: Key.up, DOWN: Key.down, LEFT: Key.left, RIGHT: Key.right, FIRE: Key.space}
        else:
            self.keys = {UP: "y", DOWN: "h", LEFT: "g", RIGHT: "j", FIRE: "f"}
        self.mask = 0

    def set_state(self, mask: int) -> None:
        for bit, key in self.keys.items():
            if mask & bit and not self.mask & bit:
                self.keyboard.press(key)
            elif self.mask & bit and not mask & bit:
                self.keyboard.release(key)
        self.mask = mask

    def send_token(self, token: int) -> None:
        # The dongle does this timing in firmware. Here the computer does it, which
        # is accurate enough for an emulator.
        self.set_state(0)
        time.sleep(0.1)
        start = time.monotonic()
        for at_ms, mask in token_timeline(token):
            time.sleep(max(0.0, start + at_ms / 1000 - time.monotonic()))
            self.set_state(mask)

    def idle(self, now: float) -> None:
        pass

    def close(self) -> None:
        self.set_state(0)


class SerialBackend:
    """Sends J and T commands to the dongle. See docs/token-spec.md."""

    KEEPALIVE_S = 1.0

    def __init__(self, device: str, baud: int = 115200, wait_for_dongle: bool = False):
        import serial

        self.port = serial.Serial(device, baud, timeout=0.2, write_timeout=0.5)
        if wait_for_dongle:
            from .dongle import hello

            version = hello(self.port)
            print(f"Dongle: {version}" if version else f"No dongle answered on {device}. Carrying on anyway.")
        self.mask = 0
        self.last_sent = 0.0
        self.unread = b""
        self.errors: list[str] = []

    def _send(self, line: str) -> None:
        # No flush here. Waiting for the bytes to drain can block the whole loop
        # if the dongle stops reading, and a stuck host is worse than a late byte.
        self.port.write((line + "\n").encode("ascii"))
        self.last_sent = time.monotonic()

    def set_state(self, mask: int) -> None:
        self.mask = mask
        self._send(f"J{mask:02X}")

    def send_token(self, token: int) -> None:
        self._send(f"T{token:02X}")

    def idle(self, now: float) -> None:
        # The dongle lets go of everything if it hears nothing for 5 seconds, so
        # repeat the state while anything is held.
        if self.mask and time.monotonic() - self.last_sent >= self.KEEPALIVE_S:
            self._send(f"J{self.mask:02X}")
        self.read_replies()

    def read_replies(self) -> list[str]:
        """Take in whatever the dongle has said. Returns the new complaints.

        The replies have to be read even when nobody cares about them. A board
        with native USB stops running when the computer stops listening.
        """
        waiting = self.port.in_waiting
        if not waiting:
            return []
        self.unread += self.port.read(waiting)
        *lines, self.unread = self.unread.split(b"\n")
        new = [text for text in (line.decode("ascii", "replace").strip() for line in lines) if text.startswith("ERR")]
        for text in new:
            print(f"  dongle: {text}")
        self.errors += new
        return new

    def close(self) -> None:
        self._send("J00")
        self.port.close()


def make(spec: str, port: str = "left"):
    """Build a backend from a command-line value: print, keys, or serial:/dev/..."""
    if spec == "print":
        return PrintBackend()
    if spec == "keys":
        return KeysBackend(port)
    if spec.startswith("serial:"):
        return SerialBackend(spec.split(":", 1)[1], wait_for_dongle=True)
    raise ValueError(f"unknown backend {spec!r}. Use print, keys or serial:<device>")

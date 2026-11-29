"""Bring-up check for a newly built dongle.

Run it with nothing but a multimeter attached and it tells you what each pin
should read. Run it again plugged into a console.
"""

from __future__ import annotations

import time

from .engine import LINE_BITS

# Joystick port pin for each line. Pin 8 is ground.
PORT_PIN = {"up": 1, "down": 2, "left": 3, "right": 4, "fire": 6}


def ask(port, command: str) -> str:
    port.reset_input_buffer()
    port.write((command + "\n").encode("ascii"))
    return port.readline().decode("ascii", "replace").strip()


def hello(port, wait_s: float = 4.0) -> str:
    """Ask the dongle who it is, and keep asking while it starts up.

    Many boards restart when the serial port opens and print start-up text for
    a second or so. Returns the version line, or "" if nothing sensible came.
    """
    deadline = time.monotonic() + wait_s
    while True:
        reply = ask(port, "?")
        if reply.startswith("heystella"):
            return reply
        if time.monotonic() >= deadline:
            return ""
        time.sleep(0.25)


def check(device: str, pause: float = 2.0, out=print, baud: int = 115200) -> bool:
    """Press each line in turn. Returns False if the dongle does not answer properly."""
    import serial

    with serial.Serial(device, baud, timeout=0.5, write_timeout=1.0) as port:
        version = hello(port)
        if not version:
            out(f"No dongle answered on {device}.")
            out("Check the cable, the device name, and that the firmware is on the board.")
            return False
        out(f"Dongle says: {version}")
        out("Put the black probe on joystick pin 8 (ground) and the red probe on the pin named below.")
        out("Plugged into a console that is switched on, a released pin reads about 5 volts and a pressed one under 0.4.")
        try:
            for name, bit in LINE_BITS.items():
                reply = ask(port, f"J{bit:02X}")
                if reply != "OK":
                    out(f"Pressing {name} failed: {reply or 'no reply'}")
                    return False
                out(f"  pressing {name:<5} now: pin {PORT_PIN[name]}")
                time.sleep(pause)
            reply = ask(port, "J00")
            out("  released. All five pins are back up.")
            return reply == "OK"
        finally:
            port.write(b"J00\n")

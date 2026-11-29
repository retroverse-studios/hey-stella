"""Turns spoken phrases into joystick states over time.

The engine knows nothing about audio or hardware. Give it a profile, a backend
and a clock. Call say() when a phrase is heard and tick() often.
"""

from __future__ import annotations

import time
from typing import Callable

from .profiles import Profile

UP, DOWN, LEFT, RIGHT, FIRE = 1, 2, 4, 8, 16
LINE_BITS = {"up": UP, "down": DOWN, "left": LEFT, "right": RIGHT, "fire": FIRE}
OPPOSITE = {"left": "right", "right": "left", "up": "down", "down": "up"}


def mask_of(lines) -> int:
    mask = 0
    for line in lines:
        mask |= LINE_BITS[line]
    return mask


def lines_of(mask: int) -> list[str]:
    return [name for name, bit in LINE_BITS.items() if mask & bit]


class Engine:
    def __init__(self, profile: Profile, backend, clock: Callable[[], float] = time.monotonic):
        self.profile = profile
        self.backend = backend
        self.clock = clock
        self.held: set[str] = set()
        # Timed presses as (start, end, lines), in the order they were asked for.
        self.pulses: list[tuple[float, float, tuple[str, ...]]] = []
        self.last_mask = 0

    def say(self, phrase: str) -> bool:
        """Act on a phrase. Returns False if the profile does not know it."""
        entry = self.profile.spoken.get(phrase)
        if entry is None:
            return False
        now = self.clock()
        if "token" in entry:
            self.backend.send_token(entry["token"])
        elif "tap" in entry:
            ms = entry.get("ms", self.profile.tap_ms)
            self.pulses.append((now, now + ms / 1000, tuple(entry["tap"])))
        elif "hold" in entry:
            for line in entry["hold"]:
                self.held.discard(OPPOSITE.get(line, ""))
                self.held.add(line)
        elif "release" in entry:
            if entry["release"] == "all":
                self.held.clear()
                self.pulses.clear()
            else:
                self.held.difference_update(entry["release"])
        elif "sequence" in entry:
            at = now
            for step in entry["sequence"]:
                if "wait" in step:
                    at += step["wait"] / 1000
                else:
                    end = at + step["ms"] / 1000
                    self.pulses.append((at, end, tuple(step["press"])))
                    at = end
        self.tick()
        return True

    def mask(self, now: float) -> int:
        pressed = set(self.held)
        for start, end, lines in self.pulses:
            if start <= now < end:
                # A timed press wins over a held opposite, and a later press over an
                # earlier one. Left and right are never down together.
                for line in lines:
                    pressed.discard(OPPOSITE.get(line, ""))
                pressed.update(lines)
        return mask_of(pressed)

    def tick(self) -> None:
        """Send the current state to the backend if it has changed."""
        now = self.clock()
        self.pulses = [p for p in self.pulses if p[1] > now]
        mask = self.mask(now)
        if mask != self.last_mask:
            self.backend.set_state(mask)
            self.last_mask = mask
        self.backend.idle(now)

    def next_deadline(self) -> float | None:
        """When tick() next needs to run, or None if nothing is scheduled."""
        now = self.clock()
        times = [t for start, end, _ in self.pulses for t in (start, end) if t > now]
        return min(times) if times else None

    def release_all(self) -> None:
        self.held.clear()
        self.pulses.clear()
        self.tick()

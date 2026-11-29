import unittest

from heystella.backends import RecordBackend, token_timeline
from heystella.engine import DOWN, FIRE, LEFT, RIGHT, UP, Engine
from heystella.profiles import Profile, load


class Clock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


def make(spoken, tap_ms=150):
    clock, backend = Clock(), RecordBackend()
    profile = Profile(name="t", title="T", mode="joystick", port="left", tap_ms=tap_ms, spoken=spoken)
    return Engine(profile, backend, clock), backend, clock


class EngineTest(unittest.TestCase):
    def test_tap_presses_then_releases(self):
        engine, backend, clock = make({"fire": {"tap": ["fire"]}})
        engine.say("fire")
        self.assertEqual(backend.states, [FIRE])
        self.assertAlmostEqual(engine.next_deadline(), 100.15)
        clock.now = 100.14
        engine.tick()
        self.assertEqual(backend.states, [FIRE])
        clock.now = 100.15
        engine.tick()
        self.assertEqual(backend.states, [FIRE, 0])
        self.assertIsNone(engine.next_deadline())

    def test_hold_latches_until_release(self):
        engine, backend, clock = make({"left": {"hold": ["left"]}, "stop": {"release": "all"}})
        engine.say("left")
        clock.now += 60
        engine.tick()
        self.assertEqual(backend.states, [LEFT])
        engine.say("stop")
        self.assertEqual(backend.states, [LEFT, 0])

    def test_hold_drops_the_opposite_direction(self):
        engine, backend, _ = make({"left": {"hold": ["left"]}, "right": {"hold": ["right"]}})
        engine.say("left")
        engine.say("right")
        self.assertEqual(backend.states, [LEFT, RIGHT])

    def test_tap_keeps_a_held_direction(self):
        engine, backend, clock = make({"right": {"hold": ["right"]}, "jump": {"tap": ["fire"]}})
        engine.say("right")
        engine.say("jump")
        clock.now += 0.2
        engine.tick()
        self.assertEqual(backend.states, [RIGHT, RIGHT | FIRE, RIGHT])

    def test_tap_against_a_held_direction_never_presses_both(self):
        engine, backend, clock = make({"right": {"hold": ["right"]}, "tap left": {"tap": ["left"]}})
        engine.say("right")
        engine.say("tap left")
        clock.now += 0.2
        engine.tick()
        self.assertEqual(backend.states, [RIGHT, LEFT, RIGHT])

    def test_sequence_runs_in_order(self):
        steps = [{"press": ["down"], "ms": 200}, {"wait": 100}, {"press": ["fire"], "ms": 150}]
        engine, backend, clock = make({"slide": {"sequence": steps}})
        engine.say("slide")
        while (deadline := engine.next_deadline()) is not None:
            clock.now = deadline
            engine.tick()
        self.assertEqual(backend.states, [DOWN, 0, FIRE, 0])
        self.assertAlmostEqual(clock.now, 100.45)

    def test_release_all_cancels_a_running_tap(self):
        engine, backend, _ = make({"fire": {"tap": ["fire"]}, "stop": {"release": "all"}})
        engine.say("fire")
        engine.say("stop")
        self.assertEqual(backend.states, [FIRE, 0])
        self.assertIsNone(engine.next_deadline())

    def test_release_named_lines(self):
        engine, backend, _ = make({"go": {"hold": ["up", "fire"]}, "cease": {"release": ["fire"]}})
        engine.say("go")
        engine.say("cease")
        self.assertEqual(backend.states, [UP | FIRE, UP])

    def test_alias_and_unknown_phrase(self):
        profile = load("generic-joystick")
        engine = Engine(profile, backend := RecordBackend(), Clock())
        self.assertTrue(engine.say("shoot"))
        self.assertEqual(backend.states, [FIRE])
        self.assertFalse(engine.say("abracadabra"))

    def test_data_mode_sends_the_token(self):
        engine = Engine(load("spell-caster"), backend := RecordBackend(), Clock())
        engine.say("ember")
        engine.say("yes")
        self.assertEqual(backend.tokens, [0x10, 0x07])
        self.assertEqual(backend.states, [])

    def test_every_shipped_profile_never_presses_opposites(self):
        from heystella.profiles import PROFILE_DIR, profile_paths

        for path in profile_paths(PROFILE_DIR):
            profile = load(path)
            clock, backend = Clock(), RecordBackend()
            engine = Engine(profile, backend, clock)
            for phrase in profile.phrases * 2:
                engine.say(phrase)
                clock.now += 0.05
                engine.tick()
            for mask in backend.states:
                self.assertFalse(mask & LEFT and mask & RIGHT, f"{path.name}: left and right together")
                self.assertFalse(mask & UP and mask & DOWN, f"{path.name}: up and down together")


class TokenTimelineTest(unittest.TestCase):
    def test_high_nibble_then_low_nibble(self):
        steps = token_timeline(0x4A)  # 4 is left. A is right and down.
        self.assertEqual(steps[:4], [(0, LEFT), (5, LEFT | FIRE), (55, LEFT), (60, 0)])
        low = RIGHT | DOWN
        self.assertEqual(steps[4:], [(110, low), (115, low | FIRE), (165, low), (170, 0)])

    def test_fire_only_while_directions_are_steady(self):
        for token in range(256):
            previous = 0
            for _, mask in token_timeline(token):
                if mask & FIRE and previous & FIRE:
                    self.assertEqual(mask, previous)
                if mask & FIRE:
                    self.assertEqual(mask & ~FIRE, previous & ~FIRE, "directions moved as fire went down")
                previous = mask
            self.assertEqual(previous, 0)


if __name__ == "__main__":
    unittest.main()

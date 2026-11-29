# Host

Not started. This is phase 0 of the [plan](../docs/PLAN.md).

A Python program that listens to a microphone, recognises words from the active profile, and turns them into joystick states or tokens. It runs on a laptop or a Raspberry Pi.

Planned pieces:

- **Profile loader.** Reads `profiles/*.toml`. Shares its rules with `tools/validate_profiles.py`.
- **Recogniser.** Vosk, with its grammar limited to the words in the profile.
- **Action engine.** Applies tap, hold, release and sequence, and keeps track of which lines are down.
- **Backends.** One sends key presses to Stella. One sends commands to the dongle over USB serial, as described in [../docs/token-spec.md](../docs/token-spec.md). One drives GPIO pins on a Raspberry Pi.
- **Latency log.** Prints the time from the end of a word to the action, because the plan depends on that number.

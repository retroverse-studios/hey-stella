# Host

A Python program that hears words and turns them into joystick actions. It runs on a laptop or a Raspberry Pi. This is phase 0 of the [plan](../docs/PLAN.md).

## Type instead of talking

Needs Python 3.11 or newer and nothing else.

```
cd host
python3 -m heystella --list
python3 -m heystella pitfall --input text
```

Type a phrase from the profile and press Return. The program prints what the joystick does.

## Use your voice

Install the speech packages. A virtual environment keeps them out of the way.

```
cd host
python3 -m venv .venv
.venv/bin/pip install -e ".[all]"
.venv/bin/python -m heystella pitfall
```

The first run downloads a 40MB speech model to `~/.cache/vosk`. After that it works offline. Speak a phrase and the program prints the action.

## Drive the Stella emulator

```
.venv/bin/python -m heystella pitfall --backend keys
```

Start the game in Stella, click its window so it has focus, and talk. The host presses Stella's default keys. macOS asks for Accessibility permission for your terminal the first time.

This has not been tried yet. If you try it, please open an issue and say how it went.

## Drive the dongle

```
.venv/bin/python -m heystella pitfall --backend serial:/dev/tty.usbmodem101
```

The device name will differ on your machine. There is no dongle firmware yet, so this only matters once phase 1 exists.

## Measure latency from a recording

```
.venv/bin/python -m heystella pitfall --input wav:take.wav
```

The recording must be 16 kHz, mono, 16-bit. The program prints each phrase with the time it was heard, then how long after the end of each word it acted. Use this to test a new profile for words that get confused.

On a Mac you can make a test recording without a microphone:

```
say -o take.wav --data-format=LEI16@16000 "right [[slnc 700]] jump [[slnc 700]] stop"
```

## How it is put together

| File | Job |
| --- | --- |
| `heystella/profiles.py` | Rules for a valid profile, and loading one. The validator in `tools/` runs this same code. |
| `heystella/recognise.py` | Vosk, limited to the profile's phrases. Acts on a word as soon as it is sure, without waiting for a pause. |
| `heystella/engine.py` | Tap, hold, release and sequence. Tracks which lines are down and never presses opposites together. |
| `heystella/backends.py` | Print, emulator keys, and USB serial. Also the timing for sending a token. |
| `heystella/__main__.py` | The command line. |

## Tests

```
python3 -m unittest discover -s tests
```

24 tests. The serial tests use a pseudo-terminal and skip themselves if `pyserial` is missing.

## Not done yet

- A backend that drives GPIO pins on a Raspberry Pi.
- A push-to-talk key, for rooms where the TV sets off the microphone.
- A live microphone run. The recogniser has only heard synthetic voices so far.

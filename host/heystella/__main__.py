"""Command line for the Hey Stella host.

    python -m heystella pitfall                       listen on the microphone, print actions
    python -m heystella pitfall --input text          type phrases instead of speaking
    python -m heystella pitfall --backend keys        press keys in the Stella emulator
    python -m heystella pitfall --backend serial:/dev/tty.usbmodem101
    python -m heystella pitfall --input wav:take.wav  run a recording and report latency
    python -m heystella --check-dongle /dev/tty.usbmodem101   test a newly built dongle
"""

from __future__ import annotations

import argparse
import queue
import sys
import threading
import time
import wave

from . import backends
from .engine import Engine
from .profiles import PROFILE_DIR, ProfileError, load, profile_paths
from .recognise import SAMPLE_RATE

CHUNK = SAMPLE_RATE // 20  # 50 ms of audio
DONE = object()


def version() -> str:
    from importlib.metadata import PackageNotFoundError, version as installed

    try:
        return installed("heystella")
    except PackageNotFoundError:
        return "(running from a checkout)"


def warn_missing(listener) -> None:
    if listener.missing:
        print("These words are not in the speech model and will never be heard: " + ", ".join(listener.missing))


def run_live(engine: Engine, items: queue.Queue, to_phrases) -> None:
    """Take microphone audio or typed lines from a queue until it ends."""
    ending = False
    while True:
        deadline = engine.next_deadline()
        if ending and deadline is None:
            return
        wait = 0.05 if deadline is None else max(0.0, min(0.05, deadline - time.monotonic()))
        try:
            item = items.get(timeout=wait)
        except queue.Empty:
            item = None
        if item is DONE:
            ending = True
        elif item is not None:
            for phrase in to_phrases(item):
                if engine.say(phrase):
                    print(f"heard: {phrase}")
                else:
                    print(f"not in this profile: {phrase}")
        engine.tick()


def run_text(engine: Engine) -> None:
    items: queue.Queue = queue.Queue()

    def read_lines():
        for line in sys.stdin:
            if line.strip():
                items.put(line.strip().lower())
        items.put(DONE)

    threading.Thread(target=read_lines, daemon=True).start()
    print("Type a phrase and press Return. Ctrl-D to finish.")
    run_live(engine, items, lambda line: [line])


def run_mic(engine: Engine, listener) -> None:
    import sounddevice

    items: queue.Queue = queue.Queue()
    stream = sounddevice.RawInputStream(
        samplerate=SAMPLE_RATE, blocksize=CHUNK, dtype="int16", channels=1,
        callback=lambda data, frames, when, status: items.put(bytes(data)),
    )
    with stream:
        print("Listening. Ctrl-C to stop.")
        run_live(engine, items, listener.accept)


def run_wav(engine: Engine, listener, path: str) -> None:
    """Play a recording through the recogniser, using the audio's own clock."""
    with wave.open(path, "rb") as wav:
        if (wav.getframerate(), wav.getnchannels(), wav.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            sys.exit(f"{path} must be 16 kHz, mono, 16-bit. Convert it first.")
        audio = wav.readframes(wav.getnframes())
    audio += bytes(SAMPLE_RATE * 2)  # a second of silence so the last word is finished off
    for start in range(0, len(audio), CHUNK * 2):
        for phrase in listener.accept(audio[start:start + CHUNK * 2]):
            print(f"{listener.heard_s:7.2f}s heard: {phrase}")
            engine.say(phrase)
        engine.tick()
    if listener.latencies:
        print("\nSeconds from the end of a word to acting on it:")
        for phrase, seconds in listener.latencies:
            print(f"  {phrase:<16} {seconds:5.2f}")
        values = sorted(s for _, s in listener.latencies)
        print(f"  median {values[len(values) // 2]:.2f}, worst {values[-1]:.2f}, {len(values)} phrases")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="heystella", description="Voice control for the Atari 2600.")
    parser.add_argument("profile", nargs="?", help="profile name such as pitfall, or a path to a .toml file")
    parser.add_argument("--backend", default="print", help="print, keys, or serial:<device>. Default print")
    parser.add_argument("--input", default="mic", help="mic, text, or wav:<file>. Default mic")
    parser.add_argument("--model", help="Vosk model name or folder. Default is the small English model")
    parser.add_argument("--list", action="store_true", help="list the profiles and stop")
    parser.add_argument("--check-dongle", metavar="DEVICE", help="press each joystick line in turn on the dongle at DEVICE, for testing a new build")
    parser.add_argument("--version", action="version", version=f"heystella {version()}")
    args = parser.parse_args(argv)

    if args.check_dongle:
        try:
            from .dongle import check

            return 0 if check(args.check_dongle) else 1
        except ImportError:
            print("That needs an extra package (serial). Install it with: pip install 'heystella[serial]'")
            return 1
        except OSError as error:
            print(error)
            return 1

    if args.list or not args.profile:
        for path in profile_paths(PROFILE_DIR):
            if path.stem != "_template":
                print(path.stem)
        if not args.list:
            print("\nPick one, for example: heystella pitfall --input text")
        return 0

    try:
        profile = load(args.profile)
    except ProfileError as error:
        print(error)
        return 1
    print(f"{profile.title}: {', '.join(profile.phrases)}")

    try:
        listener = None
        clock = time.monotonic
        if args.input != "text":
            from .recognise import VoskListener

            listener = VoskListener(profile.phrases, args.model)
            warn_missing(listener)
        if args.input.startswith("wav:"):
            clock = lambda: listener.heard_s  # noqa: E731

        if args.backend == "print" and args.input.startswith("wav:"):
            backend = backends.PrintBackend(out=lambda text: print(f"{clock():7.2f}s{text}"))
        else:
            backend = backends.make(args.backend, profile.port)
        engine = Engine(profile, backend, clock)
    except ImportError as error:
        extra = {"vosk": "voice", "sounddevice": "voice", "pynput": "keys", "serial": "serial"}.get(error.name or "", "all")
        print(f"That needs an extra package ({error.name}). Install it with: pip install 'heystella[{extra}]'")
        return 1
    except (ValueError, OSError) as error:
        # An unknown backend name, or a serial device that would not open.
        print(error)
        return 1

    try:
        if args.input == "text":
            run_text(engine)
        elif args.input == "mic":
            run_mic(engine, listener)
        elif args.input.startswith("wav:"):
            run_wav(engine, listener, args.input.split(":", 1)[1])
        else:
            print(f"unknown input {args.input!r}. Use mic, text or wav:<file>")
            return 1
    except KeyboardInterrupt:
        print()
    except ImportError as error:
        print(f"That needs an extra package ({error.name}). Install it with: pip install 'heystella[voice]'")
        return 1
    finally:
        engine.release_all()
        backend.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())

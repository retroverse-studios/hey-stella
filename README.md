# Speech to Atari 2600

Say "left" and the Atari 2600 sees a joystick pushed left.

This is an open, build-it-yourself voice controller for the 2600. It plugs into the joystick port and works with the games you already own. Homebrew authors can go further and read whole spoken words, which is what the Spell Caster demo game does.

**Status: planning.** Nothing here runs on a console yet. The plan, the wiring and the file formats are written down so people can pick holes in them.

## How it works

```
  microphone -> speech recogniser -> game profile -> dongle -> joystick port
                "jump"               jump = fire     pulls the fire pin low
```

A game profile is a short text file that says what each spoken word does in one game. "Jump" is the fire button in Pitfall! and something else in another game. Profiles live in [profiles/](profiles/) and anyone can add one.

The dongle is an ESP32-S3 board that costs about US$7, five transistors and a cut-up joystick extension cable. There is no custom circuit board. A Raspberry Pi works too.

## Where to start

| You want to | Read |
| --- | --- |
| See the whole plan | [docs/PLAN.md](docs/PLAN.md) |
| Build the dongle | [docs/hardware.md](docs/hardware.md) |
| Add voice words for a game | [profiles/README.md](profiles/README.md) |
| Add voice input to your homebrew | [docs/token-spec.md](docs/token-spec.md) |
| Help out | [CONTRIBUTING.md](CONTRIBUTING.md) |

## What is in the repo

| Folder | Contents | State |
| --- | --- | --- |
| `docs/` | Plan, hardware notes, token spec | Draft |
| `profiles/` | One TOML file per game | 5 starter profiles, untested |
| `tools/` | Profile validator | Works |
| `host/` | Python program that listens and drives the dongle or an emulator | Not started |
| `firmware/` | ESP32-S3 firmware | Not started |
| `rom/` | Test ROM and the Spell Caster game | Not started |

## Works alongside AtariVox

AtariVox makes the 2600 talk. This project makes it listen. They use different ports and do not overlap, so a game can use both.

## Licence

MIT. See [LICENSE](LICENSE).

Atari and Atari 2600 are trademarks of their owner. This is a hobby project with no connection to them.

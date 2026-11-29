# Contributing

The project is at the planning stage, so the most useful help right now is criticism of the plan and new game profiles.

## Add or fix a game profile

This needs no hardware and no programming.

1. Copy `profiles/_template.toml` and name it after the game, such as `river-raid.toml`.
2. Fill in the words. [profiles/README.md](profiles/README.md) explains each action.
3. Run `python3 tools/validate_profiles.py`. It needs Python 3.11 or newer and nothing else.
4. Open a pull request. A check runs the same validator.

Not comfortable with git? Open a "Game profile" issue, list the words and what each should do, and someone will turn it into a file.

Only say `tested_on = ["stella"]` or `["console"]` if you played the game that way with that profile. An honest empty list is more useful than a guess.

## Question the hardware or the protocol

Open an issue. Measurements beat opinions. If you have a console and a multimeter, the open questions at the bottom of [docs/hardware.md](docs/hardware.md) are a good place to start.

## Code

The host, firmware and ROM folders each have a README that says what is planned. Talk to us in an issue before writing a lot of code, because the design is still moving.

## Ground rules

- Do not add ROMs or anything else you do not have the right to share. Profiles name games. They do not contain them.
- Keep the build copyable. A change that needs a custom board or a part from one supplier needs a strong reason.
- Contributions are under the MIT licence, the same as the rest of the repo.

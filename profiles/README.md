# Game profiles

A profile tells the dongle what each spoken word does in one game. One TOML file per game.

## A complete example

```toml
[game]
title = "Space Invaders"
publisher = "Atari"
year = 1980

[profile]
author = "your-github-name"
mode = "joystick"
port = "left"
tested_on = ["stella"]
notes = "Say stop before you fire if you want to aim."

[defaults]
tap_ms = 120

[words]
left = { hold = ["left"] }
right = { hold = ["right"] }
stop = { release = "all" }
fire = { tap = ["fire"], aliases = ["shoot"] }
"step left" = { tap = ["left"] }
```

## Words

The name on the left is what the player says. Use one to four words in lower-case letters. No digits or punctuation, because the on-device recogniser rejects them. Write "two", not "2".

`aliases` lists other things the player can say for the same action.

Good words are short, common and sound different from each other. In testing, "halt" was heard as "hold" for British and Australian voices. Made-up words do not work at all, because the recognisers look words up in a pronunciation dictionary. The host warns you at start-up if a word is not in its dictionary.

## Actions

Each word has exactly one action. The lines are `up`, `down`, `left`, `right` and `fire`.

| Action | Example | What it does |
| --- | --- | --- |
| `tap` | `{ tap = ["fire"] }` | Presses, waits `tap_ms`, lets go. Lines that are already held stay held, so you can jump while running. Add `ms = 300` to change the time for one word. |
| `hold` | `{ hold = ["left"] }` | Presses and keeps pressed. Holding left lets go of right, and the same for up and down. |
| `release` | `{ release = "all" }` | Lets go of everything, or of the lines you list. |
| `sequence` | `{ sequence = [ { press = ["down"], ms = 200 }, { wait = 100 }, { press = ["fire"], ms = 150 } ] }` | Runs steps in order, for moves that need timing. |
| `token` | `{ token = 0x10 }` | Data mode only. Sends a number to a homebrew game. See [../docs/token-spec.md](../docs/token-spec.md). |

A profile that uses `hold` must have a word that uses `release`. Otherwise the player cannot stop.

Left and right can never be pressed together, and neither can up and down. A real joystick cannot do it and some games break.

## Check your profile

```
python3 tools/validate_profiles.py
```

It prints `ok` or a list of what to fix for each file.

## Trying it out

The host program in [../host/](../host/) plays a profile. From the `host` folder:

```
python3 -m heystella space-invaders --input text
```

That lets you type phrases and see what the joystick would do, with nothing to install. Speaking and driving Stella need a few packages, and [../host/README.md](../host/README.md) has the steps.

The five starter profiles have not been played by a person yet, so their `tested_on` is empty.

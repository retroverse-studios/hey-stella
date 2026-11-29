# The play page

Spell Caster in a web browser, at https://heystella.retroverse.studio/play/

The real ROM runs in the [6502.ts](https://github.com/6502ts/6502.ts) emulator. The browser's speech recognition hears the words, and the page sends each one to the game as a voice token on the emulated joystick lines, with the same timing as the dongle firmware. The browser's speech synthesis calls out the enemy's spell. A strip under the game draws the five joystick lines as they change, so a visitor can see the dongle's output for each word.

## Files

| File | What it is |
| --- | --- |
| `index.html`, `play.css` | The page |
| `core.js` | The game machine: emulator, token sender, word matching. No browser in it, so it can be tested in Node. |
| `play.js` | The screen, the wire display, microphone, voice and buttons |
| `build.sh` | Builds the three files below |
| `src/emulator-entry.js` | Which parts of 6502.ts to bundle |
| `test/core.test.js` | Plays the ROM through `core.js` |

Made by `build.sh` and not kept in git: `spell-caster.bin`, `symbols.js`, `emulator.js`, `runes.png`, `THIRD-PARTY.txt`.

## Build and try it

You need dasm, python3, node and npm.

```
sh landing/play/build.sh
python3 -m http.server --directory landing 8000
```

Then open http://localhost:8000/play/. It has to be served, because the page fetches the ROM.

`?auto` on the address makes the game play itself from the start.

## Test

```
KEEP_MODULES=/tmp/play-modules sh landing/play/build.sh
NODE_PATH=/tmp/play-modules node landing/play/test/core.test.js
```

## What has been checked

- The tests play the ROM through `core.js`: start by voice token, counter every spell to a win, lose by silence, wrong word, keyboard joystick, reset.
- The page was loaded in headless Chrome in self-play mode and reached a victory.
- The layout was checked at desktop and phone widths.

Not checked, because each needs a person: speech recognition with a real voice, the enemy's spoken voice, and the game's sound.

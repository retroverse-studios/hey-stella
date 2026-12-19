# How AI was used to make Hey Stella

Some people in the Atari 2600 scene would rather not use or build things made with AI. This page is here so they can decide with the facts in front of them. It will be updated as the project grows.

## Where the project is

The software half works on a computer. No dongle has been built, and nothing has run on a real console. The [README](README.md#status) has the state of each part.

## What generative AI models did

- Wrote most of the host program in [`host/`](host/), which hears words and turns them into joystick actions, and its tests.
- Wrote most of the dongle firmware in [`firmware/`](firmware/) and its tests.
- Wrote most of the two ROMs in [`rom/`](rom/): the token test ROM and the Spell Caster demo game, with its pictures and its sound.
- Drafted the game profiles in [`profiles/`](profiles/) and the profile validator.
- Drafted most of the text: the plan, the token spec, the hardware notes, the build guide, the reference list and the README.
- Built the landing page and the browser play page in [`landing/`](landing/).

## What I did

I had the idea for Hey Stella and I direct the work. I used the models for brainstorming and for trying out versions. I review and approve what is published. I am a long-time watcher of the scene, not a 2600 expert.

## The song

*Frost for the Ember*, the song on the game's page, is not in the cartridge. Generative AI models wrote its words, from the manual, and made its music and singing. Michael Borck picked it by ear from three takes. [How the song was made](https://third-voice.retroverse.studio/making-of.html) is told in the Third Voice project, which keeps a song for each game.

## What AI did not make

No AI model writes or changes anything while you play. The speech recognition is a separate, existing engine:

- [Vosk](https://alphacephei.com/vosk/), by Alpha Cephei, is the offline speech recogniser the host uses. Hey Stella did not train it and does not change it.
- The play page uses the browser's own Web Speech API to hear words and to speak, and the [6502.ts](https://github.com/6502ts/6502.ts) emulator by Christian Speckner and contributors to run the ROM.
- The host also uses pynput, pyserial and sounddevice. The ROMs are built with [dasm](https://dasm-assembler.github.io/). [Stella](https://stella-emu.github.io/) is the emulator the host presses keys in.
- The dongle is built from parts made by others: an ESP32-S3 board, five transistors and a joystick extension cable.

[`docs/REFERENCES.md`](docs/REFERENCES.md) lists every outside source, with its author, and says whether it was read, tested or only pointed to.

## How the work is checked

- The host has 31 automated tests. They cover the engine, the word matcher, the serial link over a pseudo-terminal, and the firmware's token timing against the host's.
- The firmware's protocol code has 10 tests that run on a computer, and a check compiles the firmware for four boards. It has never run on a board.
- A check validates every game profile, builds both ROMs for NTSC and PAL, and confirms each is 4096 bytes.
- The play page has a test that plays the Spell Caster ROM through the page's own code.
- In a headless emulator, the token test ROM read all 255 token values and both ROMs held 262 lines a frame on NTSC and 312 on PAL.
- The recogniser has been tried with synthetic voices only.

Not checked, because each needs a person or a part: a live microphone, a real voice, how the game sounds, whether any profile plays well, a built dongle, and a real console. Mistakes may remain. If you find one, please [open an issue](https://github.com/retroverse-studios/hey-stella/issues) or send a pull request.

## The project history

All fourteen commits so far carry a co-author line that names the model which helped. A co-author line marks a commit, not each change inside it. Treat the whole of Hey Stella as made with AI help.

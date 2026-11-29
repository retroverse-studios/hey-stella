# Speech-to-Atari 2600: Project Plan

Nov 29, 2026 · @Michael Borck

The plan is to build one device and one token format, then reuse them across a voice joystick, a voice-aware homebrew, and a WiFi cart transport. Each phase ends in something that works on its own.

## Core design decision

Define a **voice token**: a one-byte ID per recognised word (for example `01` = left, `02` = fire, `10` = "open"). Everything downstream consumes tokens:

- Joystick mode maps tokens to pin states.
- Data mode sends the token over the joystick port.
- PlusROM mode sends the same token over WiFi.

The homebrew game then has one input layer, and the transport is swappable.

## Phase 1: Voice joystick

Goal: say "left" and Pitfall Harry moves. This works with every existing game.

- **Hardware:** Pi Zero 2 W, a USB or I2S mic, a DE-9 female lead, and five NPN transistors or one ULN2003 to pull the lines low. Power the Pi separately and share ground; do not run it from the port's 5V pin.
- **Pins:** 1 up, 2 down, 3 left, 4 right, 6 fire, 8 ground.
- **Software:** Python with Vosk in restricted-grammar mode, limited to about 10 words. This is fast, offline and accurate.
- **Vocabulary:** directions, fire, stop, plus latching ("go left" holds until "stop").
- **Stretch:** pitch-to-paddle mode for Kaboom!, which needs a digital potentiometer on pins 5 and 9.

**Exit test:** play a slow game start to finish by voice, and measure word-to-action latency.

## Phase 2: Data mode and test ROM

Goal: the Atari displays the ID of the word you said.

- **Same hardware, new firmware mode.** The four direction lines carry a nibble and fire acts as "data valid". Send a byte as two nibbles, each held for two frames, so the game can sample once per frame during VBLANK.
- **Test ROM:** read SWCHA and INPT4, assemble the byte, and show it as hex digits.
- **Emulator tip:** because the protocol is just joystick states, the ROM can be tested in Stella by pressing direction and fire combinations before any hardware exists.

**Exit test:** 100 spoken words, 100 correct IDs on screen.

## Phase 3: The game

Goal: one small homebrew that only makes sense with voice.

- Keep the vocabulary to 16 to 32 words and keep the design turn-based or slow, so latency does not matter.
- Strong candidates: a spell-casting duel (say the incantation before the enemy's timer runs out), or a three-room voice adventure with verb and noun pairs.
- Add a joystick fallback (a menu to pick words) so it is playable in an emulator and by people without the dongle.

## Phase 4: Second transport and speech out

- **PlusROM:** add a build that reads tokens from the PlusCart's receive buffer, fed by a small web endpoint that a phone or the Pi posts to. Gopher2600 emulates PlusROM, so this is testable without hardware.
- **AtariVox:** plug it into the right port for spoken replies. The voice dongle stays on the left port.

## Phase 5: Package it

- Port the firmware to an ESP32-S3 or Pi Pico plus a keyword-spotting model for a self-contained, instant-on dongle.
- Publish the token spec, the wiring, and the 6502 input routine, so other homebrewers can add voice support.

## Future work

- Composite video capture and screen understanding for high-level commands ("grab the key"). A camera pointed at the screen is the alternative, but a capture stick avoids glare and scan-roll problems.
- Speaker-trained custom wake words.
- Two-player voice on both ports.

## Risks to check early

| Risk | Mitigation |
| --- | --- |
| Latency feels bad | Measure in Phase 1; choose the Phase 3 game design around the real number |
| TV audio triggers the mic | Headset or directional mic, and a push-to-talk option |
| Nibble read mid-transition | Fire-as-strobe plus two-frame hold; verify in Phase 2 |

## Next step

Start Phase 1 and Phase 2 together: the test ROM can be written and checked in the emulator while the parts arrive.

- [ ] Order parts: Pi Zero 2 W, mic, DE-9 female lead, ULN2003
- [ ] Draft the token table (word to one-byte ID)
- [ ] Write the Pi keyword-spotting script
- [ ] Write the DASM test ROM and verify it in Stella

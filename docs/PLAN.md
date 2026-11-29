# Hey Stella: project plan

Revised 2026-11-29. The first draft is in git history at commit `292830b`. Sources are in [REFERENCES.md](REFERENCES.md).

The project was first called Speech-to-Atari 2600. Stella was Atari's codename for the 2600.

The goal is a cheap, open, build-it-yourself voice input for the Atari 2600. Say "left" and the console sees a joystick pushed left. It has to work with the games people already own, and it has to give homebrew authors a way to read whole spoken words.

## The short version

- One dev board, five transistors and a cut-up extension cable. No custom PCB.
- The reference board is an ESP32-S3. It starts as a USB-controlled dongle and later runs speech recognition on its own, with the same wiring.
- Each game gets a small text file that maps spoken words to joystick actions. Anyone can write one and test it in an emulator with no hardware.
- A homebrew game can go further and receive a one-byte token per word. Spell Caster is the demo for that.

## Does skipping the custom PCB make sense?

Yes. Here is the reasoning, so it can be checked.

A 2600 joystick is five switches that short a pin to ground. The console pulls each line up to 5V and a game reads them about once per frame, so 60 times a second on NTSC. Nothing on the port is faster than a human thumb. Any microcontroller made this century can keep up with jumper wires on a breadboard.

A PCB would buy neatness and nothing else. It would cost a design, a minimum order, and it would make the project harder to copy. Perfboard or a breadboard does the job. If the design settles and people want a tidy version, a PCB can come later as an optional extra, with the breadboard build kept as the reference.

One part of the circuit does matter. The lines sit at 5V and most cheap boards are 3.3V, so the board should not touch the lines directly. See [hardware.md](hardware.md).

## Design decisions

### Voice tokens

Every recognised word becomes a one-byte token. Everything after the recogniser works on tokens.

- Joystick mode turns a token into pin states using the game's profile. Existing games work.
- Data mode sends the token itself to the console over the joystick port. Homebrew games read it.
- PlusROM mode, later, sends the same token over WiFi to a PlusCart.

A homebrew game then has one input routine, and the transport can change underneath it. The format is in [token-spec.md](token-spec.md).

### Game profiles

"Jump" means the fire button in one game and up in another. A profile is a TOML file per game that says what each word does. Profiles are how the community contributes, so they need no hardware and no programming to write. See [../profiles/README.md](../profiles/README.md).

### Where recognition runs

Three places, in the order we build them.

1. **A laptop or a Raspberry Pi, with Vosk.** Vosk takes a plain word list, runs offline, and needs no training. It is the fastest route to something working.
2. **The ESP32-S3 itself, with Espressif's ESP-SR.** Its MultiNet model recognises up to about 200 command phrases offline. You give it phrases and it does not need training per word, which is what makes community word lists possible on a board this cheap.
3. **A web page.** The first version exists: [Spell Caster in a browser](https://heystella.retroverse.studio/play/), with the browser doing the listening and the talking. Web Serial to a real dongle comes later.

Things I ruled out, and why:

- **A trained keyword model on a Pi Pico.** Each vocabulary needs its own recordings and its own training run. That kills per-game word lists.
- **Fixed-vocabulary voice modules** such as the VC-02, DFRobot DF2301Q or Elechouse V3. They cost a few dollars, but the words are baked in by a vendor tool or trained per speaker. Fine for one game, wrong for a shared library.
- **Cloud speech.** It adds latency and an account, and the dongle should work in a shed with no WiFi.

## Hardware tiers

| Tier | What you need | Rough cost | Recognition runs on |
| --- | --- | --- | --- |
| 0 | A computer with a mic and Stella | Free | The computer |
| 1 | ESP32-S3 board, 5 transistors, cut extension cable | About US$10 | The computer, over USB |
| 2 | Tier 1 plus an INMP441 microphone | About US$13 | The dongle |
| Pi | Pi Zero 2 W, USB mic, the same transistor stage | About US$30 | The Pi |

Tier 0 matters most for the community. Someone with a laptop can write a profile for their favourite game tonight.

The Pi tier stays supported because the Python host runs on it unchanged, and plenty of people have a Pi in a drawer. It is no longer the reference build. It costs three times as much and takes half a minute to boot.

Any board with USB serial can run tier 1, including a Pi Pico or an Arduino. The ESP32-S3 is the reference because it is the only cheap one that reaches tier 2.

## Phases

Each phase ends in something that works alone.

### Phase 0: voice to emulator

Python host, Vosk, and a backend that presses keys in Stella. Write the profile loader and the first profiles here.

Exit test: play a slow game from start to finish by voice in Stella. Record the delay from the end of a word to the action.

**Status: built, exit test not yet run.** The host is in [../host/](../host/). What has been checked so far, all on a Mac:

- The recogniser heard 33 of 33 spell words and 25 of 27 joystick phrases, using three synthetic voices with US, British and Australian accents. Both misses were "halt" heard as "hold fire" by the British and Australian voices, and that alias is gone.
- A sentence of unrelated chatter triggered nothing.
- The host acted between 0.2 seconds before and 0.4 seconds after the end of each word. It can be early because Vosk commits to a word before it finishes when the choice is small.

Synthetic voices are clean and patient. A person in a room with a TV on will do worse. Still to do, and they need a person: speak into a real microphone, and let the host press keys in Stella, which macOS will ask permission for.

### Phase 1: the dongle, driven over USB

Build the transistor stage. Write firmware that takes joystick states over USB serial and sets the pins. Add a serial backend to the host.

Exit test: the same game, on a real console. Check with a multimeter that a pressed line reads below 0.4V at the port.

**Status: firmware and build guide written, no board built.** The firmware is in [../firmware/](../firmware/). Its logic is tested on a computer and the host has driven it over a fake serial port. `heystella --check-dongle` presses each line in turn for testing a new build.

### Phase 2: data mode and a test ROM

Firmware sends a token as two nibbles on the direction lines, with fire as the strobe. A small ROM reads it and shows the byte as two hex digits. The ROM can be tested in Stella with the keyboard before the dongle exists.

Exit test: 100 spoken words, 100 correct bytes on screen.

**Status: ROM built and passing in an emulator.** See [../rom/token-test/](../rom/token-test/). All 255 token values read back correctly on NTSC and PAL builds when driven with the host's timing. The exit test itself waits for the dongle.

### Phase 3: Spell Caster

A small original game that needs voice to make sense. A wizard duel. The enemy starts a spell, and you have to say the counter before its timer runs out.

**Status: written, and played only by a script.** The game is in [../rom/spell-caster/](../rom/spell-caster/) with its manual. It runs on NTSC and PAL in an emulator. An automated player has won and lost duels by voice token and by joystick, with every frame the right length.

How the design constraints turned out:

- 11 words. Eight spells plus start, yes and no. All eight spell words were heard correctly in the recogniser tests.
- Spell names are real English words. Vosk and MultiNet work from a pronunciation dictionary, and they cannot hear "Zarathuk".
- The first spell gives you 3.7 seconds and the hardest gives 1.6. Those are guesses until a person plays it. A wrong word costs time and not a heart, so one misheard word does not lose the round.
- With a joystick, left and right choose a spell and fire casts it. The game works out which you have from how you start it.

Exit test: someone plays three duels by voice, on a console or in Stella, and says whether the timing is fair.

### Phase 4: standalone dongle

Add the I2S microphone. Port recognition to ESP-SR so the dongle works with no computer. Profiles load over USB. Picking a profile needs a decision. A button that cycles through them is the simple answer, and a small web page served by the board is the comfortable one.

Exit test: plug in power and the joystick lead, say a word within five seconds of power-on, and the game responds.

### Phase 5: speech out and a second transport

- **AtariVox.** It goes in the right port and speaks, while the dongle listens on the left port. Spell Caster's enemy can say its spell out loud. AtariVox is a speech synthesiser and a save chip, so it does not overlap with this project. It completes it.
- **PlusROM.** A build of the game that reads tokens from a PlusCart's receive buffer, fed by a small web endpoint. Gopher2600 emulates PlusROM, so this can be tested without hardware.

### Phase 6: make it easy to copy

- A build guide with photos, written for someone who has never soldered.
- The token spec and the 6502 input routine published for other homebrew authors.
- A profile gallery on retroverse.studio, generated from this repo.

## Later

- Paddle games. Pitch or volume to paddle position needs a digital potentiometer on pins 5 and 9.
- Two players, one dongle per port.
- Auto-repeat actions such as "rapid fire".
- Composite video capture, so high-level commands like "grab the key" can look at the screen.
- The joystick port is the same on the Atari 8-bit computers, the 7800, the Commodore 64 and the Amiga. Joystick mode should work on all of them. Untested.

## Risks to check early

| Risk | How we find out |
| --- | --- |
| Latency feels bad | First numbers are good: under half a second on synthetic speech. Measure again with a person, and again on the console in phase 1. |
| TV audio triggers the mic | Try a headset mic and a push-to-talk button. Phase 0 will show how bad it is. |
| Similar words get confused | Already seen once, halt against hold. Run each new profile through the host with a recording before trusting it. |
| A nibble is read mid-change | Fire as strobe and a hold longer than two frames. Verify in phase 2. |
| ESP-SR is less accurate than Vosk | Build a tier 2 prototype before promising it. If it falls short, tier 1 and the Pi still work. |
| Power from the joystick port | Unknown budget on pin 7. Use USB power until someone measures it. |

## Next steps

- [x] Pick a project name. Hey Stella.
- [x] Phase 0 host: profile loader, Vosk recogniser, emulator and serial backends.
- [x] Write the data-mode test ROM and check it in an emulator.
- [x] Publish the host as `heystella` on PyPI and put up a landing page.
- [ ] Order parts for one dongle. The list is in [hardware.md](hardware.md).
- [ ] Play a game by voice in Stella with a real microphone. This is the phase 0 exit test.
- [x] Phase 1 and 2 firmware: `J` and `T` commands. Tested on a computer, never run on a board.
- [ ] Build the first dongle by following [build-guide.md](build-guide.md), and fix the guide.
- [x] Write Spell Caster. It plays in an emulator and only a script has played it.
- [x] Put Spell Caster on the web with the browser's speech recognition and voice.
- [ ] Play Spell Caster by voice and tune the timing for a real person. The web page is the quickest way.

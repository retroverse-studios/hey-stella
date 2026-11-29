# References

Every outside source this project leans on, and what we took from each. If a doc in this repo states a fact about hardware or someone else's software, the source should be here.

Links were checked on 2026-11-29. AtariAge and raspberrypi.com block automated checks, so those were opened from search results and not re-fetched.

Each entry is marked with how far I trust it:

- **Read** means the relevant part was read and the claim in our docs comes from it.
- **Tested** means we ran it here and saw the behaviour ourselves.
- **Pointer** means it is the right place to look, but nothing in our docs depends on its details yet.

## The Atari 2600

**Stella Programmer's Guide**, Steve Wright, Atari, 1979. Reconstructed by Charles Sinnett, 1993.
https://www.qotile.net/minidig/docs/stella.pdf
Read. Section 5.3 gives the `SWCHA` bit for each joystick direction on both ports. Section 12.2 and the `VBLANK` register description cover the fire button inputs `INPT4` and `INPT5`, and the latch that bit 6 of `VBLANK` turns on. The bit tables in [hardware.md](hardware.md) and the latch warning in [token-spec.md](token-spec.md) come from here.

**Atari joystick port**, Wikipedia.
https://en.wikipedia.org/wiki/Atari_joystick_port
Read. The nine-pin layout and which machines share it. Source for the pin table in [hardware.md](hardware.md) and the list of other computers in the plan.

**Current from the 2600/7800 controller port**, AtariAge forum thread, 2003.
https://forums.atariage.com/topic/29830-current-from-26007800-controller-port/
Pointer. Asks how much current pin 7 can supply. The search result showed the question without an answer, which is why [hardware.md](hardware.md) says to power the board from USB.

## Emulators and build tools

**Stella**, the Atari 2600 emulator, version 7.0.
https://stella-emu.github.io/
Manual: https://stella-emu.github.io/docs/index.html
Read. The manual lists the default keys: arrows and Space for the left joystick, and Y, H, G, J and F for the right. The host's keys backend uses those. The `-joyallow4` option lets left and right be pressed together, which hand-typed tokens can need.

**dasm**, the 6502 macro assembler.
https://dasm-assembler.github.io/
Tested. Builds `rom/token-test/token-test.asm` for NTSC and PAL.

**Gopher2600**, an Atari 2600 emulator in Go, by JetSetIlly.
https://github.com/JetSetIlly/Gopher2600
PlusROM package: https://pkg.go.dev/github.com/jetsetilly/gopher2600/hardware/memory/cartridge/plusrom
Pointer. It emulates PlusROM, so the phase 5 WiFi transport can be tested without a PlusCart.

## Speech recognition

**Vosk**, offline speech recognition, by Alpha Cephei.
https://alphacephei.com/vosk/
Models: https://alphacephei.com/vosk/models
Code: https://github.com/alphacep/vosk-api
Python package: https://pypi.org/project/vosk/
Tested. The host uses the `vosk-model-small-en-us-0.15` model, about 40MB, with the grammar limited to one profile's phrases plus `[unk]`. Results are in [PLAN.md](PLAN.md) under phase 0.

**ESP-SR**, Espressif's speech recognition library for the ESP32.
Command words: https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/speech_command_recognition/README.html
Audio front end: https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/audio_front_end/README.html
Code: https://github.com/espressif/esp-sr
Examples: https://github.com/espressif/esp-skainet
Read, command word page only. It says MultiNet runs offline on the ESP32-S3, supports up to 200 command phrases including custom ones, and lets you add, remove or change phrases while running. Phrases cannot contain digits or special characters, which is why the profile validator rejects them. MultiNet6 takes English phrases as plain words. MultiNet7 takes phonemes, which Espressif's tool generates. We have not run ESP-SR yet. Its accuracy next to Vosk is unknown.

**6502.ts**, an Atari 2600 emulator in TypeScript, by Christian Speckner and contributors. MIT licence.
https://github.com/6502ts/6502.ts
Tested. Version 1.1.4 runs Spell Caster on the play page. `landing/play/build.sh` bundles the parts used, and the licences of everything bundled are published beside the page.

**Web Speech API**, MDN.
https://developer.mozilla.org/en-US/docs/Web/API/Web_Speech_API
Pointer. The play page uses its speech recognition for the player's words and its speech synthesis for the enemy's voice. Recognition could not be tested here, because it needs a person and a microphone.

**Web Serial API**, MDN.
https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API
Pointer. For the later browser version that talks to the dongle with nothing installed.

### Voice modules we decided against

Listed so nobody has to repeat the search. The reasons are in [PLAN.md](PLAN.md).

- DFRobot Gravity offline voice recognition module, DF2301Q. https://wiki.dfrobot.com/SKU_SEN0539-EN_Gravity_Voice_Recognition_Module_I2C_UART
- Elechouse Voice Recognition Module V3. https://github.com/elechouse/VoiceRecognitionV3
- Ai-Thinker VC series voice modules. https://docs.ai-thinker.com/en/voice_module

Pointer for all three. I ruled them out from general knowledge of how they work, fixed or per-speaker vocabularies, and did not read these pages closely. Worth a second look if ESP-SR disappoints.

## Hardware parts

**ESP32-S3-DevKitC-1**, Espressif.
https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/index.html
Pointer. The reference board. Pin choices in [hardware.md](hardware.md) are suggestions until a board is built.

**ULN2003A** datasheet, Texas Instruments, SLRS027.
https://www.ti.com/lit/ds/symlink/uln2003a.pdf
Read. Collector-emitter saturation voltage is 0.9V typical and 1.1V maximum at 100mA. The joystick lines carry far less current, so the real figure will be lower, but a Darlington cannot go much under 0.7V. This is why [hardware.md](hardware.md) recommends single transistors.

**2N3903 and 2N3904** datasheet, onsemi.
https://www.onsemi.com/pdf/datasheet/2n3903-d.pdf
Pointer. The transistor in the reference build.

**INMP441** I2S microphone datasheet, InvenSense.
https://invensense.tdk.com/wp-content/uploads/2015/02/INMP441.pdf
Pointer. The microphone for the standalone tier.

**Raspberry Pi Zero 2 W**.
https://www.raspberrypi.com/products/raspberry-pi-zero-2-w/
Pointer. The alternative build.

## AtariVox and SaveKey

**AtariVox+**, sold by AtariAge.
https://store.atariage.com/products/atarivox-speech-synthesizer
Read. A speech synthesiser and memory card for the controller port. It speaks and does not listen, which is why it pairs with this project and does not replace it.

**AtariVox, a few oddities**, AtariAge forum thread.
https://forums.atariage.com/topic/258479-atarivox-few-oddities/page/3
Read. The SpeakJet's ready signal is on pin 2 of the controller port, which is `SWCHA` bit 1 on the right port.

**Stella's AtariVox emulation source**.
https://github.com/stella-emu/stella/blob/master/src/emucore/AtariVox.cxx
Pointer. The clearest description of how a game talks to an AtariVox, for phase 5.

**SaveKey Plus**, Hackaday project.
https://hackaday.io/project/165992-savekey-plus
Pointer. An open design that uses the same port and shows what a small peripheral there looks like.

## PlusCart and PlusROM

**PlusCart**, by Wolfgang Stubig.
http://pluscart.firmaplus.de/
Code: https://gitlab.com/firmaplus/atari-2600-pluscart
Related: https://github.com/Al-Nafuur/United-carts-of-atari
Thread: https://forums.atariage.com/topic/297172-pluscart-an-inexpensive-diy-wifi-multicart/
Pointer. A WiFi cartridge. A PlusROM game writes to a send buffer and reads from a receive buffer, and the cartridge does the networking. Phase 5 depends on the exact register addresses, which we have not looked up yet.

## Software the host uses

- **pynput**, by Moses Palmér. Presses keys for the emulator backend. https://pypi.org/project/pynput/ Not yet tested against Stella.
- **pyserial**. Talks to the dongle. https://pypi.org/project/pyserial/ Tested against a pseudo-terminal.
- **sounddevice**. Reads the microphone. https://pypi.org/project/sounddevice/ Not yet tested with a live microphone.
- **TOML**. The profile file format. https://toml.io/en/

## Things we looked for and did not find

- **A current limit for pin 7** of the controller port. Atari 8-bit computer pinouts quote 50mA for their 5V pins. That is a different machine and we have not applied it.
- **A 6532 RIOT datasheet with input voltage levels.** The 0.8V low threshold in [hardware.md](hardware.md) is the standard TTL figure, assumed for these chips and not confirmed from a datasheet. A multimeter on a real console will settle it.
- **Measured accuracy for ESP-SR's MultiNet** on short command words.

## Learned by testing here

These are not from any source. We found them by running things, and they are recorded so they are not lost.

- Writing 43 to `TIM64T` after the three sync lines gave a 260-line frame in the headless emulator. 44 for vertical blank and 36 for overscan gave 262. The test ROM uses those.
- A US-English Vosk model heard "halt" in British and Australian synthetic voices as "hold fire". The alias was removed from the generic profile.
- Vosk acts on a word slightly before it ends when the grammar is small. On clean synthetic speech the host acted between 0.2 seconds before and 0.4 seconds after the end of each word.
- `tcdrain` on a serial port blocks until the other end reads. The host no longer waits for it.
- In Spell Caster the overscan timer needed 35, not the 36 the test ROM uses, because the timer is set later in the line. The gap between right and one line too many was 4 cycles.
- A drawing routine that returns after its last line and leaves the next WSYNC to its caller can run past the end of the line. Spell Caster's word routine did, and drew the right half of the screen again on the left for one line. It now ends with a WSYNC of its own.
- A playfield pixel is about seven TV lines wide. A 16-pixel rune over 50 lines came out twice as wide as tall. 10 pixels over 60 lines looks square.
- Spell Caster's tokens for shield and banish press up and down together. Stella drops those unless started with `-joyallow4 1`.
- `requestAnimationFrame` never fires in headless Chrome under a virtual time budget, so a page whose game loop depends on it looks frozen in a test. The play page uses a timer.
- Vosk 0.3.45 on PyPI has no macOS build. 0.3.44 does. The package asks for 0.3.44 or newer so a Mac install works.

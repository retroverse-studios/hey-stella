# Voice token spec

Draft 1. The data-mode timing below passes in an emulator on NTSC and PAL. It has not met a real console or a real dongle yet, so expect changes.

A voice token is one byte that stands for one recognised word or phrase. This file covers the token numbers, how a token travels over the joystick port, and how a computer talks to the dongle.

## Token numbers

| Range | Use |
| --- | --- |
| `$00` | No word. Never sent. |
| `$01` to `$0F` | Core words, the same in every game. |
| `$10` to `$7F` | Game words. Each game's profile assigns them. |
| `$80` to `$FF` | Reserved. |

### Core words

| Token | Word |
| --- | --- |
| `$01` | up |
| `$02` | down |
| `$03` | left |
| `$04` | right |
| `$05` | fire |
| `$06` | stop |
| `$07` | yes |
| `$08` | no |
| `$09` | start |
| `$0A` | pause |

`$0B` to `$0F` are spare. A game that wants its own word for "fire" lists that word as an alias in its profile, and the token stays `$05`.

## Joystick mode

No tokens reach the console. The dongle looks the word up in the game's profile and presses or releases lines, the way a hand on a joystick would. The dongle never presses left and right together, or up and down together, because some games misbehave when a real joystick could not have produced the input.

## Data mode

The dongle sends the token itself, as two 4-bit halves on the direction lines. Fire means "the directions hold valid data now".

### Bits

A pressed line is a 1. This matches what the game gets after it reads `SWCHA` and inverts it.

| Bit of the nibble | Line | `SWCHA` bit, left port |
| --- | --- | --- |
| 3 | right | 7 |
| 2 | left | 6 |
| 1 | down | 5 |
| 0 | up | 4 |

### Timing

The dongle does not know where the console is in its frame, so each step lasts longer than two frames. Times below cover both NTSC and PAL.

Before a token, all lines are released for at least 100 ms.

| Time | What the dongle does |
| --- | --- |
| 0 ms | Sets the high nibble on the direction lines |
| 5 ms | Presses fire |
| 55 ms | Releases fire |
| 60 ms | Releases the directions |
| 110 ms | Sets the low nibble |
| 115 ms | Presses fire |
| 165 ms | Releases fire |
| 170 ms | Releases the directions |

One token takes 170 ms. The firmware does this timing. A computer sending steps over USB would add jitter. The host has the same table in `token_timeline()` in `host/heystella/backends.py`, for driving an emulator.

### Reading it on the console

Once per frame, during vertical blank:

1. Read `INPT4`. If fire is not pressed, note that and stop.
2. If fire is pressed and was not pressed last frame, read `SWCHA`, invert it, and keep the top four bits.
3. If this is the first nibble since idle, store it as the high half and start a timer of 12 frames.
4. If it is the second, combine the halves. That is the token.
5. If the timer runs out before the second nibble, throw the first away.

Leave bit 6 of `VBLANK` clear so the fire input is not latched. With the latch on, `INPT4` stays low after the first press and the second nibble is lost.

A working routine is `ReadToken` in [../rom/token-test/token-test.asm](../rom/token-test/token-test.asm). It is 81 bytes and uses six bytes of RAM.

### Testing without a dongle

The protocol is ordinary joystick states, so a keyboard can type a token into Stella. Hold the directions for a nibble, tap fire, repeat. Nobody can type that inside 12 frames, so the test ROM turns the timeout off when the left difficulty switch is at A. Nibbles that need left and right together only work if Stella's option to allow all four joystick directions is on.

### What has been checked

The host's timing was played into the test ROM in a headless emulator. All 255 token values arrived correctly on both the NTSC and PAL builds. A set of 12 awkward values was also sent at seven different offsets against the start of the frame, and all arrived. This says the protocol is sound. It says nothing yet about a real console, contact bounce, or cable length.

### Open questions

- **Telling a dongle from a joystick.** A real joystick cannot press left and right together. The dongle could send that state at power-on as a greeting, and a game could switch to voice input when it sees it.
- **Error checking.** There is none. If phase 2 shows wrong bytes, add a third nibble as a checksum.
- **Speed.** 170 ms per token suits Spell Caster. A faster game would need shorter holds, tested on real hardware.

## Computer to dongle

Plain text over USB serial at 115200 baud, one command per line, so a serial terminal is enough to test a board.

| Command | Meaning |
| --- | --- |
| `J<hh>` | Set the joystick state. Bit 0 up, bit 1 down, bit 2 left, bit 3 right, bit 4 fire. `J10` presses fire, `J00` releases everything. |
| `T<hh>` | Send token `hh` in data mode. |
| `?` | Reply with the firmware name and version. |

The dongle answers `OK` or `ERR <reason>` to each line. Lines end in a newline, and a carriage return before it is ignored.

- `T` lets go of any held lines first, waits 100 ms, then sends. Up to 8 tokens can wait in a queue. A ninth gets `ERR queue full`.
- `J` while a token is being sent gets `ERR busy sending a token`.
- `T00` gets an error, because token `$00` means no word.

The host repeats the current `J` state once a second. If the dongle hears nothing for 5 seconds while a line is held, it releases everything. A crashed host should not leave a game stuck walking left.

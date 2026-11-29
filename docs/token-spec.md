# Voice token spec

Draft 0. Expect changes until phase 2 passes its exit test.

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

1. Idle. All lines released for at least 100 ms.
2. Set the high nibble on the direction lines.
3. 5 ms later, press fire. Hold for 50 ms.
4. Release fire, then release the directions. Wait 50 ms.
5. Set the low nibble. 5 ms later, press fire. Hold for 50 ms.
6. Release everything.

One token takes about 160 ms. The firmware does this timing. A computer sending steps over USB would add jitter.

### Reading it on the console

Once per frame, during vertical blank:

1. Read `INPT4`. If fire is not pressed, note that and stop.
2. If fire is pressed and was not pressed last frame, read `SWCHA`, invert it, and keep the top four bits.
3. If this is the first nibble since idle, store it as the high half and start a timer of about 10 frames.
4. If it is the second, combine the halves. That is the token.
5. If the timer runs out before the second nibble, throw the first away.

Leave bit 6 of `VBLANK` clear so the fire input is not latched. With the latch on, `INPT4` stays low after the first press and the second nibble is lost.

### Testing without a dongle

The protocol is ordinary joystick states, so a keyboard can type a token into Stella. Hold the directions for a nibble, tap fire, repeat. Nibbles that need left and right together only work if Stella's option to allow all four joystick directions is on.

### Open questions

- **Telling a dongle from a joystick.** A real joystick cannot press left and right together. The dongle could send that state at power-on as a greeting, and a game could switch to voice input when it sees it.
- **Error checking.** There is none. If phase 2 shows wrong bytes, add a third nibble as a checksum.
- **Speed.** 160 ms per token suits Spell Caster. A faster game would need shorter holds, tested on real hardware.

## Computer to dongle

Plain text over USB serial at 115200 baud, one command per line, so a serial terminal is enough to test a board.

| Command | Meaning |
| --- | --- |
| `J<hh>` | Set the joystick state. Bit 0 up, bit 1 down, bit 2 left, bit 3 right, bit 4 fire. `J10` presses fire, `J00` releases everything. |
| `T<hh>` | Send token `hh` in data mode. |
| `?` | Reply with the firmware name and version. |

The dongle answers `OK` or `ERR <reason>` to each line.

The host repeats the current `J` state once a second. If the dongle hears nothing for 5 seconds while a line is held, it releases everything. A crashed host should not leave a game stuck walking left.

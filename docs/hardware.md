# Hardware

Everything here is off-the-shelf and fits on a breadboard. Prices are rough late-2026 figures from the usual hobby sellers.

## Parts for one dongle

| Part | Cost | Notes |
| --- | --- | --- |
| ESP32-S3 dev board, N16R8 variant | US$6 to 9 | 16MB flash and 8MB PSRAM. The speech models in phase 4 need both. |
| 5 NPN transistors, 2N3904 or BC547 or 2N2222 | Under $1 | One per joystick line. |
| 5 resistors, 10k | Under $1 | One per transistor base. |
| 9-pin joystick extension cable | $3 to 5 | Cut it in half. See below. |
| INMP441 I2S microphone | $2 to 3 | Only for the standalone tier. Skip it at first. |
| Breadboard and jumper wires | $3 | Or perfboard once it works. |

About $10 without the microphone.

### The cable

A bare DE-9 socket from an electronics shop often will not seat in the console, because the 2600's ports are recessed. The old trick is to buy a controller extension cable, the kind sold for the Sega Mega Drive or Genesis, and cut it in half. The moulded socket fits and you get colour-coded wires.

Check two things with a multimeter before wiring. First, that all nine pins have a wire, because some cheap cables leave pins out. Second, which colour goes to which pin, because there is no standard.

## The joystick port

Looking at the pins of the console's port:

```
  1   2   3   4   5
    6   7   8   9
```

| Pin | Joystick use |
| --- | --- |
| 1 | Up |
| 2 | Down |
| 3 | Left |
| 4 | Right |
| 5 | Paddle B |
| 6 | Fire |
| 7 | +5V out |
| 8 | Ground |
| 9 | Paddle A |

The console pulls pins 1, 2, 3, 4 and 6 up to 5V. A joystick switch shorts one of them to pin 8. The game reads a 0 for pressed.

On the left port the four directions arrive in the top half of the `SWCHA` register. Bit 7 is right, bit 6 is left, bit 5 is down and bit 4 is up. The right port uses bits 3 to 0 in the same order. Fire arrives at `INPT4` for the left port and `INPT5` for the right, on bit 7. This is from Atari's Stella Programmer's Guide, section 5.3.

## The driver stage

Each of the five lines gets one transistor.

```
                      joystick line (pin 1, 2, 3, 4 or 6)
                             |
                             C
  GPIO ----[ 10k ]------ B  (NPN)
                             E
                             |
                           ground (pin 8, and the board's GND)
```

GPIO high turns the transistor on and pulls the line to ground. The console sees a press. GPIO low leaves the line alone.

Why not wire the GPIO pins straight to the port? Two reasons.

- The lines idle at 5V and ESP32 pins are rated for 3.3V.
- An unpowered board would drag the lines down through its protection diodes, and the console would see a stuck joystick. With transistors, a dongle with no power looks like a joystick nobody is touching.

### Alternatives

- **2N7000 MOSFETs** work the same way and need no base resistor.
- **74HCT05 or 74LVC07**, one chip with six open-drain outputs. Tidy if you have one.
- **PC817 optocouplers** if you want the board electrically isolated from the console.
- **ULN2003.** The first draft of the plan suggested this. I would test before trusting it. It is a Darlington array, and a Darlington cannot pull its output much below 0.7V. The console's chips want under 0.8V for a clean low. That is too close. A single transistor gets down to about 0.1V.

## Power

Power the board from USB. A phone charger, a power bank or the laptop all work. Connect the board's ground to pin 8 so both sides agree on 0V.

Leave pin 7 unconnected for now. The port's 5V supply was meant for small loads, and I have not found a current figure I trust. An ESP32-S3 with its radio off draws little enough that it may work. Someone needs to measure it before the guide tells people to do it.

## Raspberry Pi build

A Pi Zero 2 W uses the same five-transistor stage on five GPIO pins. Add a USB microphone and an OTG adapter. The Pi runs the Python host directly, so there is no separate firmware. Budget about $30 with an SD card.

## Suggested pin assignment

These are what the firmware uses, in `firmware/heystella/config.h`. They avoid the ESP32-S3's boot, USB and flash pins. Nobody has built a board with them yet. A Pi Pico or an Arduino uses pins 2 to 6 in the same order.

Step-by-step assembly and testing is in [build-guide.md](build-guide.md).

| Line | Joystick pin | ESP32-S3 GPIO |
| --- | --- | --- |
| Up | 1 | 4 |
| Down | 2 | 5 |
| Left | 3 | 6 |
| Right | 4 | 7 |
| Fire | 6 | 15 |

## What is not known yet

- Whether the transistors switch on for a moment while the board resets. If they do, a 100k resistor from each board pin to ground fixes it.

- Whether pin 7 can power the board.
- Whether a ULN2003 is good enough on a real console.
- How well a bare INMP441 hears speech across a room with a TV on.

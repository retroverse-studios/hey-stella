# Firmware

Firmware for the Hey Stella dongle. It takes commands over USB serial and works the five joystick lines through five transistors. Wiring is in [../docs/hardware.md](../docs/hardware.md) and the step-by-step build is in [../docs/build-guide.md](../docs/build-guide.md).

**It has never run on a board.** It compiles for the ESP32-S3, the Pi Pico and the Arduino Uno, and its logic is tested on a computer. The first person to flash it will find out the rest.

## Put it on a board

Arduino IDE: open `heystella/heystella.ino`, pick your board and port, Upload.

PlatformIO:

```
pio run -d firmware -t upload              # ESP32-S3-DevKitC-1, UART socket
pio run -d firmware -e esp32s3-usb -t upload   # ESP32-S3 boards with one USB socket
pio run -d firmware -e pico -t upload
pio run -d firmware -e uno -t upload
```

Pins are in `heystella/config.h`.

## Commands

Plain text at 115200 baud, one per line. A serial terminal is enough to try them.

| Send | Meaning | Reply |
| --- | --- | --- |
| `J<hh>` | Set the joystick. Bit 0 up, 1 down, 2 left, 3 right, 4 fire. `J10` presses fire, `J00` lets go. | `OK` |
| `T<hh>` | Send token `hh` to a game that reads tokens. Up to 8 can wait in a queue. | `OK` |
| `?` | Who are you? | `heystella 0.1.0` |

Anything else gets `ERR` and a reason. The full protocol is in [../docs/token-spec.md](../docs/token-spec.md).

If a line is held and no command arrives for 5 seconds, the dongle lets go of everything.

## How it is put together

| File | Job |
| --- | --- |
| `heystella/protocol.h` | Command parsing, the token timing and the safety timeout. Plain C++ with no Arduino calls. |
| `heystella/heystella.ino` | Reads serial, asks `protocol.h` what to press, sets the pins. |
| `heystella/config.h` | Which pin is which line. |
| `test/test_protocol.cpp` | Tests for `protocol.h` that run on a computer. |

Keeping the logic out of the `.ino` file is what lets it be tested with no board.

## Tests

```
c++ -std=c++11 -Wall -Wextra -Werror -I firmware/heystella firmware/test/test_protocol.cpp -o test_protocol
./test_protocol
```

The host's tests also build this and go further. They check the token timing here is identical to the host's, and they run the firmware logic as a program and drive it from the host over a pseudo-terminal, as if it were a real dongle.

What has been checked:

- The firmware's own tests pass, including the timeout across the 49-day wrap of the millisecond clock.
- Its token timing matches the host's for all 256 values.
- Its output, played into the token test ROM in an emulator, was read back correctly 1020 times out of 1020 on NTSC and the same on PAL.

What has not: anything involving real pins, real USB, or a real console.

## Not started

Speech recognition on the board itself, phase 4 of the [plan](../docs/PLAN.md). That needs an I2S microphone and Espressif's ESP-SR, and it will be built with ESP-IDF, not Arduino.

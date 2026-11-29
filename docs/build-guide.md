# Build guide

How to build one Hey Stella dongle, in the order that catches mistakes early.

**Nobody has followed this guide yet.** The firmware and the host are tested against each other on a computer, but no dongle exists. If you build one, you are the first. Please open an issue and say what was wrong or unclear.

Parts, the port pinout and the reasons behind the circuit are in [hardware.md](hardware.md). You also need a multimeter.

## 1. Put the firmware on the board

Do this before any wiring. A board that answers is one less thing to doubt later.

With the Arduino IDE:

1. Install the board package for your board. For an ESP32-S3 that is "esp32 by Espressif Systems" in the Boards Manager.
2. Open `firmware/heystella/heystella.ino`.
3. Choose your board and port, then Upload.

With PlatformIO:

```
pio run -d firmware -t upload
```

An ESP32-S3-DevKitC-1 has two USB sockets. Use the one marked UART. If your board has a single USB socket, turn on "USB CDC On Boot" in the Arduino IDE's Tools menu, or build with `pio run -d firmware -e esp32s3-usb -t upload`.

Then install the host and ask the board who it is:

```
pipx install "heystella[all]"
heystella --check-dongle /dev/tty.usbserial-0001
```

The check needs heystella 0.1.1 or newer. `heystella --version` tells you what you have. Until 0.1.1 is on PyPI, install from the repo: `pipx install "heystella[all] @ git+https://github.com/retroverse-studios/hey-stella"`.

The device name differs between machines. On a Mac look at `ls /dev/tty.usb*`. On Linux it is usually `/dev/ttyUSB0` or `/dev/ttyACM0`. On Windows it is a COM port such as `COM3`.

You should see `Dongle says: heystella 0.1.0`, then five lines of "pressing". Nothing is wired yet, so nothing else happens. If there is no answer, fix that before going on.

## 2. Build one transistor stage and test it

![One driver stage](images/driver-stage.svg)

On a breadboard:

- Board pin for **fire** to one end of a 10k resistor. On an ESP32-S3 that is GPIO 15.
- Other end of the resistor to the transistor's base.
- Emitter to the board's GND.
- Leave the collector free for now.

Transistor legs are not in the same order on every part. With the flat face towards you and the legs down, a 2N3904 or 2N2222 reads emitter, base, collector from the left. A BC547 reads collector, base, emitter. Check the datasheet for yours.

Test it with an LED and no console:

- Board 3.3V pin to a 330 ohm resistor, to the LED's long leg.
- LED's short leg to the collector.

Run `heystella --check-dongle` again. The LED should light for two seconds when it says "pressing fire" and stay dark the rest of the time. If it is lit all the time, the transistor is in backwards. If it never lights, check the resistor goes to the middle leg and the LED is the right way round.

## 3. Build the other four

Repeat for up, down, left and right. Move the LED to each collector in turn and run the check each time.

| Line | ESP32-S3 pin | Pico or Arduino pin | Joystick port pin |
| --- | --- | --- | --- |
| Up | GPIO 4 | 2 | 1 |
| Down | GPIO 5 | 3 | 2 |
| Left | GPIO 6 | 4 | 3 |
| Right | GPIO 7 | 5 | 4 |
| Fire | GPIO 15 | 6 | 6 |

To use other pins, edit `firmware/heystella/config.h`.

Take the LED and its resistor off when all five work.

## 4. Prepare the cable

Cut the extension cable in half and keep the end with the socket that fits the console. Strip the wires.

Set the multimeter to continuity. For each of pins 1, 2, 3, 4, 6 and 8, find the wire that beeps and label it. Hole numbers are moulded into most sockets. If not, the diagram is in [hardware.md](hardware.md), and remember that a socket is the mirror image of the console's pins.

Tape off the wires for pins 5, 7 and 9. Pin 7 carries 5V from the console and must not touch anything.

## 5. Connect the cable

- Wire for pin 1 to the **up** transistor's collector. Pins 2, 3, 4 and 6 to down, left, right and fire.
- Wire for pin 8 to the board's GND, where the emitters already go.

Before plugging in, check with the multimeter that no joystick wire is shorted to its neighbour, and that pin 7's wire touches nothing.

## 6. First test on a console

1. Console off. Plug the cable into the left joystick port.
2. Power the board from USB.
3. Put in a game you know and switch the console on. It should behave as if a joystick is plugged in and nobody is touching it.
4. Run `heystella --check-dongle` and watch the screen. The player should move up, down, left and right, then fire.

If a direction is wrong, two cable wires are swapped. If the game acts as though a button is held all the time, a transistor stage is stuck on. Unplug and go back to step 3.

Now measure. Black probe on the pin 8 wire, red probe on a joystick wire. Released should read about 5V. Pressed should read under 0.4V. If pressed reads 0.6V or more, the transistor is not switching fully. Try a smaller base resistor, 4.7k or 2.2k. Please tell us what you measured, because nobody has yet.

## 7. Play by voice

```
heystella pitfall --backend serial:/dev/tty.usbserial-0001
```

Say "right", "jump", "stop".

## 8. Send a token

This needs the token test ROM on the console, which means a flash cartridge such as a Harmony, UnoCart or PlusCart. Build the ROM as described in [../rom/README.md](../rom/README.md), then:

```
heystella spell-caster --backend serial:/dev/tty.usbserial-0001
```

Say "ember". The yellow digits should read 10 and the blue count should go up by one.

## What can go wrong that we already know about

- **The board resets when the serial port opens.** Many boards do this. The check waits a moment, but if the first command is lost, run it again.
- **Nothing is pressed for five seconds, then everything lets go.** That is the safety timeout. The host repeats held states every second to prevent it. If you are typing commands by hand in a serial terminal, it will let go on you.
- **The transistor stage is on while the board is in reset.** If a game sees a blip when you plug the board in, add a 100k resistor from each board pin to GND.

// Which pin drives which joystick line. Change this file for your board.
//
// Each pin goes through a resistor to the base of one NPN transistor, and the
// transistor pulls a joystick line to ground. See docs/hardware.md.

#ifndef HEYSTELLA_CONFIG_H
#define HEYSTELLA_CONFIG_H

#if defined(ARDUINO_ARCH_ESP32)
// ESP32-S3-DevKitC-1. These avoid the boot, USB and flash pins.
#define PIN_UP 4
#define PIN_DOWN 5
#define PIN_LEFT 6
#define PIN_RIGHT 7
#define PIN_FIRE 15
#else
// Raspberry Pi Pico (GP2 to GP6), Arduino Uno and most other boards (D2 to D6).
#define PIN_UP 2
#define PIN_DOWN 3
#define PIN_LEFT 4
#define PIN_RIGHT 5
#define PIN_FIRE 6
#endif

// With the NPN transistor stage, a HIGH pin presses the line. If you build a
// stage that works the other way round, swap these two.
#define LEVEL_PRESSED HIGH
#define LEVEL_RELEASED LOW

#define SERIAL_BAUD 115200

#endif

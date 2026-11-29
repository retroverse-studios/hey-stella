// Hey Stella dongle firmware.
//
// Takes commands over USB serial and works the five joystick lines of an
// Atari 2600 through five transistors.
//
//   J<hh>  set the joystick. Bit 0 up, 1 down, 2 left, 3 right, 4 fire.
//          J10 presses fire. J00 lets go of everything.
//   T<hh>  send one voice token to a game that reads them.
//   ?      reply with the firmware name and version.
//
// Opens in the Arduino IDE as it is, or builds with PlatformIO from the
// firmware folder. All the logic is in protocol.h. This file only touches pins.

#include "config.h"
#include "protocol.h"

static const uint8_t PINS[5] = {PIN_UP, PIN_DOWN, PIN_LEFT, PIN_RIGHT, PIN_FIRE};

static heystella::Dongle dongle;
static uint8_t shown = 0;

static void show(uint8_t mask) {
  for (uint8_t i = 0; i < 5; i++) {
    digitalWrite(PINS[i], (mask >> i) & 1 ? LEVEL_PRESSED : LEVEL_RELEASED);
  }
  shown = mask;
}

void setup() {
  // Set the level before making the pin an output, so nothing is pressed for
  // an instant at power-on.
  for (uint8_t i = 0; i < 5; i++) {
    digitalWrite(PINS[i], LEVEL_RELEASED);
    pinMode(PINS[i], OUTPUT);
    digitalWrite(PINS[i], LEVEL_RELEASED);
  }
  Serial.begin(SERIAL_BAUD);
}

void loop() {
  while (Serial.available() > 0) {
    const char* reply = dongle.receive((char)Serial.read(), millis());
    if (reply) Serial.println(reply);
  }
  uint8_t mask = dongle.update(millis());
  if (mask != shown) show(mask);
}

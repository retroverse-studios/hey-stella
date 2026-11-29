# Firmware

Not started. Phases 1, 2 and 4 of the [plan](../docs/PLAN.md).

Firmware for the Hey Stella dongle, an ESP32-S3 board. Wiring is in [../docs/hardware.md](../docs/hardware.md).

1. **Phase 1.** Read `J` commands from USB serial and set five GPIO pins. Release everything if the host goes quiet.
2. **Phase 2.** Add the `T` command, which sends a token to the console with the timing in [../docs/token-spec.md](../docs/token-spec.md).
3. **Phase 4.** Add the I2S microphone and Espressif's ESP-SR, so the dongle recognises words with no computer attached.

The serial protocol is plain text, so a Pi Pico or an Arduino can run phases 1 and 2 with a port of this code.

# ROMs

Atari 2600 programs for Hey Stella, written in 6502 assembly for dasm.

## Token test ROM

In [token-test/](token-test/). It reads tokens sent in data mode and shows the last byte as two hex digits, with a count of tokens beside it. It proves the protocol in [../docs/token-spec.md](../docs/token-spec.md) before any game depends on it.

![The test ROM showing token 12 and a count of 01](../docs/images/token-test.png)

Build it with dasm:

```
cd rom/token-test
dasm token-test.asm -f3 -otoken-test.bin              # NTSC
dasm token-test.asm -f3 -DPAL=1 -otoken-test-pal.bin  # PAL
```

On screen:

- Yellow digits on the left are the last token.
- Blue digits on the right count the tokens received. The count wraps after FF.
- The background turns red while the ROM holds the first half of a token and waits for the second.
- The Reset switch clears both numbers.
- Left difficulty at B gives up on a half token after 12 frames. At A it waits forever, so you can enter a token by hand.

What has been checked: both builds hold a steady frame, 262 lines for NTSC and 312 for PAL. All 255 token values arrive correctly when driven with the host's timing in a headless emulator. The timeout and the Reset switch work. It has not run on a real console.

The `ReadToken` routine in the source is the part to copy into your own game.

## Spell Caster

Not started. This is a sketch and will change.

An original game that needs voice to make sense. You are a wizard in a duel. The enemy begins a spell and a timer starts. Each enemy spell has one counter, and you have to say it before the timer ends. Counter in time and the spell bounces back. Get it wrong or stay silent and you take the hit. Rounds get faster.

- About eight spell words to start. They must be real English words that sound different from each other. Ember, frost, thunder, shield, mirror, shadow, heal and banish were all heard correctly in the first recogniser tests.
- With an AtariVox in the right port, the enemy speaks its spell and you answer out loud.
- Without a dongle, the joystick picks a word from a menu, so the game still plays in an emulator.
- The word list lives in `profiles/spell-caster.toml`.

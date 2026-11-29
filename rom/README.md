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

In [spell-caster/](spell-caster/). An original wizard duel that you play by speaking. The enemy casts a spell, a timer runs down, and you say the counter before it runs out.

![Spell Caster's title screen](../docs/images/spell-caster-title.png)

It runs in an emulator on NTSC and PAL and an automated player has won and lost by voice token and by joystick. No person has played it yet. How to play, how to build and what has been checked are in [spell-caster/README.md](spell-caster/README.md).

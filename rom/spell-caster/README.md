# Spell Caster

A wizard duel for the Atari 2600 that you play by speaking. It is the demo game for Hey Stella, and an original game.

![The title screen](../../docs/images/spell-caster-title.png)

**It has only been played by a script so far.** The game runs in an emulator on NTSC and PAL, and an automated player has won and lost duels by voice token and by joystick. No person has played it, and it has not run on a real console.

## Play it in a browser

https://heystella.retroverse.studio/play/

The page runs this ROM in an emulator. Your browser's speech recognition hears the words and the page sends them to the game as voice tokens, on the joystick lines, with the dongle's timing. The browser's own voice calls out the enemy's spell, which is the job an AtariVox would do. The code is in [../../landing/play/](../../landing/play/).

## How to play

The enemy wizard is at the top right. You are at the bottom left. The enemy raises its arms, a spell appears, and the bar across the middle starts to shrink. Say the counter before the bar is gone and the spell bounces back and costs the enemy a heart. If the bar runs out, you lose a heart.

![A shadow spell on its way, with the timer bar under it](../../docs/images/spell-caster-duel.png)

| The enemy casts | You say | Why |
| --- | --- | --- |
| ember, a flame | **frost** | Ice puts out fire |
| frost, a snowflake | **ember** | Fire melts ice |
| thunder, a storm cloud | **shield** | A shield stops the bolt |
| shadow, a skull | **banish** | Banish the dark |

Two more words:

- **mirror** turns back any spell. You get two per duel. They are the blue blocks at the bottom left.
- **heal** gives back one heart. You get one per duel. It is the green block at the bottom right. Healing does not stop the spell that is coming, so say the counter afterwards.

The wrong word costs you a quarter of the bar. A mirror or a heal you do not have does nothing.

![The eight runes](../../docs/images/spell-caster-runes.png)

Top row: ember, frost, thunder, shadow. Bottom row: shield, banish, mirror, heal.

Your hearts are top left and the enemy's are top right. Empty the enemy's hearts and you win the duel. The next wizard has more hearts and a faster bar. The game ends when your hearts are gone. The bar on the victory and defeat screens counts the wizards you have beaten.

The rune beside your wizard shows the last word the game heard, so you can tell a misheard word from a wrong one.

## Starting

On the title screen:

- Say **start** to play by voice.
- Or hold the fire button for a third of a second to play with a joystick.

The Reset switch goes back to the title.

## Playing with a joystick

For people with no dongle, and for trying the game in an emulator.

Left and right step through your six spells. The rune beside your wizard shows the one that is ready. Fire casts it.

## Playing in the Stella emulator

Build the ROM first, as described below.

With the keyboard as a joystick:

```
stella spell-caster.bin
```

Hold Space on the title screen. Arrow keys choose a spell and Space casts it.

By voice:

```
stella -joyallow4 1 spell-caster.bin
heystella spell-caster --backend keys
```

Click the Stella window so it has the keyboard, then say "start". The `-joyallow4 1` option is needed because "shield" and "banish" use tokens that press up and down together, which Stella blocks unless told otherwise. A real dongle has no such limit.

Nobody has tried the voice route in Stella yet. The host has pressed keys in tests and the game has read tokens in tests, but the two have not met.

## On a real console

You need a flash cartridge such as a Harmony, UnoCart or PlusCart, and a Hey Stella dongle in the left joystick port. Run:

```
heystella spell-caster --backend serial:/dev/tty.usbserial-0001
```

The words and their tokens are in [../../profiles/spell-caster.toml](../../profiles/spell-caster.toml).

## Build

You need [dasm](https://dasm-assembler.github.io/).

```
cd rom/spell-caster
dasm spell-caster.asm -f3 -ospell-caster.bin              # NTSC
dasm spell-caster.asm -f3 -DPAL=1 -ospell-caster-pal.bin  # PAL
```

The PAL build has PAL colours and 312 lines. It runs at 50 frames a second, so its timers are about a fifth slower than NTSC.

## Changing the pictures

The runes, the wizards and the words are drawn as text in [gfx.py](gfx.py). Edit them, then:

```
python3 gfx.py --show     # print them to check
python3 gfx.py            # write gfx.asm
```

Then build again. A rune is drawn as its left half and the game mirrors it, so runes are always symmetrical.

## How it works inside

| Part | What it does |
| --- | --- |
| `ReadToken` | Reads a voice token from the joystick port. The same routine as the token test ROM. |
| `GameLogic` | The rules. One small routine per state: title, wind-up, incoming, reflect, hit, victory, defeat. |
| `Prepare` | Decides what every part of the picture shows this frame, before drawing starts. |
| `DuelScreen`, `TextScreen` | Draw the picture as a stack of bands. |
| `gfx.asm` | The pictures, made by `gfx.py`. |

The game tells a dongle from a joystick by how the game is started. A token holds the fire line down for 3 frames at a time, so fire held for 20 frames can only be a person.

It fits in a plain 4K cartridge with about 1.8K free, and uses 62 of the console's 128 bytes of RAM.

## What has been checked

An automated player ran the game in a headless emulator, using the same token timing the dongle firmware produces.

- Every frame is 262 lines on NTSC and 312 on PAL, in every state.
- By voice with every counter right, it wins duel after duel and the enemy gains hearts each time.
- Saying nothing loses three hearts and reaches the defeat screen. A restart is ignored for a second and a half, then taken.
- A wrong word takes four segments off the bar. Heal works once and does nothing at full hearts. Two mirrors work and a third does nothing.
- By joystick, a short tap does not start the game and a hold does. Left and right wrap round. Fire casts the chosen spell.
- "Ember" and "no" on the title do nothing. "Start" and "yes" begin a game.
- All four enemy spells turn up.
- Sound registers change during play. Nobody has listened to it.

What has not been checked: whether it is fun, whether the timing is fair for a real voice, how it sounds, and anything on a real console.

## Not done

- Speech from an AtariVox, so the enemy says its spell out loud.
- A level number on screen.
- A PAL timing adjustment.

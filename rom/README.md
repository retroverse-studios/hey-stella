# ROMs

Not started. Phases 2 and 3 of the [plan](../docs/PLAN.md).

Atari 2600 programs for this project, written in 6502 assembly for dasm.

## Token test ROM

Reads tokens sent in data mode and shows the last byte as two hex digits. It proves the protocol in [../docs/token-spec.md](../docs/token-spec.md) before any game depends on it. It can be tested in Stella with the keyboard.

## Spell Caster

An original game that needs voice to make sense. This is a sketch and will change.

You are a wizard in a duel. The enemy begins a spell and a timer starts. Each enemy spell has one counter, and you have to say it before the timer ends. Counter in time and the spell bounces back. Get it wrong or stay silent and you take the hit. Rounds get faster.

- About eight spell words to start. They must be real English words that sound different from each other, such as ember, frost, thunder and shield.
- With an AtariVox in the right port, the enemy speaks its spell and you answer out loud.
- Without a dongle, the joystick picks a word from a menu, so the game still plays in an emulator.
- The word list lives in `profiles/spell-caster.toml`.

## Input routine

The 6502 routine that reads a token will be a separate file under the MIT licence, so other homebrew authors can paste it into their own games.

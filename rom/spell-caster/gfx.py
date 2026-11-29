#!/usr/bin/env python3
"""Draws Spell Caster's pictures as text and writes them out as gfx.asm.

    python3 gfx.py            write gfx.asm beside this file
    python3 gfx.py --show     print the pictures, to check them by eye

Edit the pictures below, run this, then rebuild the ROM. Standard library only.
"""

from pathlib import Path
import sys

# ---------------------------------------------------------------------------
# Spell runes. Each is drawn as its LEFT half, 5 wide and 10 tall. The game
# mirrors it to make a 10-wide picture, so the right-hand column here is the
# middle of the rune. Order matters: it is the spell's token minus $10.
# ---------------------------------------------------------------------------
RUNES = {
    "ember": """
        ....X
        ....X
        ...XX
        ..XXX
        ..XXX
        .XXXX
        .XXX.
        .XX..
        .XX..
        ..XXX
    """,
    "frost": """
        ....X
        X...X
        .X..X
        ..X.X
        XXXXX
        XXXXX
        ..X.X
        .X..X
        X...X
        ....X
    """,
    "thunder": """
        ..XXX
        .XXXX
        XXXXX
        .XXXX
        ...X.
        ..X..
        ..XX.
        ...X.
        ..X..
        .X...
    """,
    "shield": """
        XXXXX
        X...X
        X...X
        X.XXX
        X...X
        X...X
        .X..X
        .X..X
        ..X.X
        ...XX
    """,
    "mirror": """
        ..XXX
        .X...
        X....
        X....
        X....
        .X...
        ..XXX
        ....X
        ....X
        ....X
    """,
    "shadow": """
        ..XXX
        .XXXX
        XXXXX
        X..XX
        X..XX
        XXXX.
        .XXXX
        ..XXX
        ..X.X
        ..X.X
    """,
    "heal": """
        .XX..
        XXXX.
        XXXXX
        XXXXX
        XXXXX
        .XXXX
        ..XXX
        ...XX
        ....X
        .....
    """,
    "banish": """
        X...X
        .X...
        ..XXX
        ..XXX
        X.XXX
        X.XXX
        ..XXX
        ..XXX
        .X...
        X...X
    """,
}

# ---------------------------------------------------------------------------
# The wizard, 8 wide and 10 tall. Both wizards use these two pictures in
# different colours.
# ---------------------------------------------------------------------------
WIZARDS = {
    "idle": """
        ...XX...
        ..XXXX..
        .XXXXXX.
        ..X..X..
        ..XXXX..
        .XXXXXX.
        X.XXXX.X
        ..XXXX..
        .XXXXXX.
        XXXXXXXX
    """,
    "cast": """
        ...XX...
        ..XXXX..
        XXXXXXXX
        X.X..X.X
        X.XXXX.X
        .XXXXXX.
        ..XXXX..
        ..XXXX..
        .XXXXXX.
        XXXXXXXX
    """,
}

# ---------------------------------------------------------------------------
# Words, in a 3 by 5 font. The screen is 40 playfield columns wide.
# ---------------------------------------------------------------------------
FONT = {
    "A": ".X. X.X XXX X.X X.X", "C": "XXX X.. X.. X.. XXX", "D": "XX. X.X X.X X.X XX.",
    "E": "XXX X.. XX. X.. XXX", "F": "XXX X.. XX. X.. X..", "H": "X.X X.X XXX X.X X.X",
    "I": "XXX .X. .X. .X. XXX", "L": "X.. X.. X.. X.. XXX", "O": "XXX X.X X.X X.X XXX",
    "P": "XXX X.X XXX X.. X..", "R": "XX. X.X XX. X.X X.X", "S": "XXX X.. XXX ..X XXX",
    "T": "XXX .X. .X. .X. .X.", "V": "X.X X.X X.X X.X .X.", "Y": "X.X X.X .X. .X. .X.",
    " ": ".. .. .. .. ..",
}
WORDS = ["SPELL", "CASTER", "SAY START", "HOLD FIRE", "VICTORY", "DEFEATED", ""]
WORD_NAMES = ["SPELL", "CASTER", "SAYSTART", "HOLDFIRE", "VICTORY", "DEFEATED", "NOTHING"]


def rows_of(picture: str, width: int) -> list[str]:
    rows = [line.strip() for line in picture.strip().splitlines()]
    assert len(rows) == 10 and all(len(r) == width for r in rows), picture
    return rows


def word_rows(word: str) -> list[str]:
    """Five strings of 40 characters with the word centred."""
    lines = [""] * 5
    for i, letter in enumerate(word):
        glyph = FONT[letter].split()
        for r in range(5):
            lines[r] += ("." if i else "") + glyph[r]
    width = len(lines[0])
    assert width <= 40, f"{word} is {width} columns wide"
    left = (40 - width) // 2
    return [("." * left + line).ljust(40, ".") for line in lines]


def playfield_bytes(row: str) -> list[int]:
    """Six register values for one 40-column row: PF0, PF1, PF2 left, then right.

    PF0 shows bits 4 to 7 left to right, PF1 shows bit 7 first, PF2 bit 0 first.
    """
    out = []
    for half in (row[:20], row[20:]):
        pf0 = sum(1 << (4 + i) for i in range(4) if half[i] == "X")
        pf1 = sum(1 << (7 - i) for i in range(8) if half[4 + i] == "X")
        pf2 = sum(1 << i for i in range(8) if half[12 + i] == "X")
        out += [pf0, pf1, pf2]
    return out


def byte_line(values) -> str:
    return "        .byte " + ",".join(f"%{v:08b}" for v in values)


def build() -> str:
    out = ["; Made by gfx.py. Do not edit by hand: change the pictures there and run it again.", ""]

    out.append("; Runes, left half only, bottom row first. Bit 7 is the middle column.")
    for name, picture in RUNES.items():
        rows = rows_of(picture, 5)
        out.append(f"Rune_{name}:")
        out.append(byte_line(sum(1 << (3 + i) for i in range(5) if row[i] == "X") for row in reversed(rows)))
    out.append("BlankGfx:")
    out.append(byte_line([0] * 10))
    names = list(RUNES) + [None]
    out.append("RuneLo:")
    out.append("        .byte " + ",".join(f"<Rune_{n}" if n else "<BlankGfx" for n in names))
    out.append("RuneHi:")
    out.append("        .byte " + ",".join(f">Rune_{n}" if n else ">BlankGfx" for n in names))
    out.append("")

    out.append("; Wizards, bottom row first. Bit 7 is the left column.")
    for name, picture in WIZARDS.items():
        rows = rows_of(picture, 8)
        out.append(f"Wizard_{name}:")
        out.append(byte_line(sum(1 << (7 - i) for i in range(8) if row[i] == "X") for row in reversed(rows)))
    out.append("WizardLo:")
    out.append("        .byte <Wizard_idle,<Wizard_cast")
    out.append("WizardHi:")
    out.append("        .byte >Wizard_idle,>Wizard_cast")
    out.append("")

    out.append("; Words. Six tables, one per playfield register and side, five rows a word.")
    out.append("; Kept inside one page so the kernel's timing does not change.")
    all_rows = [row for word in WORDS for row in word_rows(word)]
    columns = list(zip(*(playfield_bytes(row) for row in all_rows)))
    out.append("        align 256")
    for i, name in enumerate(WORD_NAMES):
        out.append(f"WORD_{name} = {i * 5}")
    for label, values in zip(["WordPF0L", "WordPF1L", "WordPF2L", "WordPF0R", "WordPF1R", "WordPF2R"], columns):
        out.append(f"{label}:")
        for start in range(0, len(values), 5):
            out.append(byte_line(values[start:start + 5]))
    out.append("")
    return "\n".join(out)


def show() -> None:
    for name, picture in RUNES.items():
        print(name)
        for row in rows_of(picture, 5):
            print("   " + (row + row[::-1]).replace(".", " ").replace("X", "#"))
    for name, picture in WIZARDS.items():
        print("wizard", name)
        for row in rows_of(picture, 8):
            print("   " + row.replace(".", " ").replace("X", "#"))
    for word in WORDS:
        for row in word_rows(word):
            print(row.replace(".", " ").replace("X", "#"))
        print()


if __name__ == "__main__":
    if "--show" in sys.argv:
        show()
    else:
        target = Path(__file__).with_name("gfx.asm")
        target.write_text(build() + "\n", encoding="utf-8")
        print(f"wrote {target.name}")

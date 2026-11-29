#!/bin/sh
# Builds what the play page needs and cannot be kept in git:
#
#   spell-caster.bin   the game, assembled from rom/spell-caster
#   symbols.js         where the game keeps its variables, so the page can read them
#   emulator.js        the 6502.ts emulator, bundled for the browser
#
# Needs dasm, python3, node and npm. Run it from anywhere:
#
#   sh landing/play/build.sh
#
# node_modules is made in a temporary folder, not here. This repo is often
# checked out on drives that cannot hold npm's symbolic links.
set -eu

HERE=$(cd "$(dirname "$0")" && pwd)
ROM_DIR="$HERE/../../rom/spell-caster"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

echo "Assembling Spell Caster"
(cd "$ROM_DIR" && dasm spell-caster.asm -f3 -o"$WORK/spell-caster.bin" -s"$WORK/spell-caster.sym" >"$WORK/dasm.log") || {
    cat "$WORK/dasm.log"
    exit 1
}
test "$(wc -c <"$WORK/spell-caster.bin" | tr -d ' ')" = 4096 || { cat "$WORK/dasm.log"; echo "the ROM is not 4096 bytes"; exit 1; }
cp "$WORK/spell-caster.bin" "$HERE/spell-caster.bin"

echo "Writing symbols.js"
python3 - "$WORK/spell-caster.sym" "$HERE/symbols.js" <<'PY'
import re, sys
wanted = ["state", "enemySpell", "voiceMode", "hp", "enemyHp", "mirrors", "heals", "wins", "timerSeg", "lastCast"]
found = {}
for line in open(sys.argv[1], errors="replace"):
    m = re.match(r"(\S+)\s+([0-9a-fA-F]{4})\b", line)
    if m and m.group(1) in wanted:
        found[m.group(1)] = int(m.group(2), 16)
missing = [name for name in wanted if name not in found]
if missing:
    sys.exit(f"symbols missing from the ROM: {missing}")
body = ", ".join(f"{name}: 0x{found[name]:02X}" for name in wanted)
open(sys.argv[2], "w").write(
    "// Made by build.sh from the ROM's symbol table. Do not edit.\n"
    "(function (root) {\n"
    f"  var symbols = {{ {body} }};\n"
    "  if (typeof module === 'object' && module.exports) module.exports = symbols;\n"
    "  else root.SpellCasterSymbols = symbols;\n"
    "})(this);\n"
)
PY

echo "Bundling the emulator"
cp "$HERE/package.json" "$WORK/"
if [ -f "$HERE/package-lock.json" ]; then
    cp "$HERE/package-lock.json" "$WORK/"
    (cd "$WORK" && npm ci --silent --no-audit --no-fund)
else
    (cd "$WORK" && npm install --silent --no-audit --no-fund)
fi
mkdir -p "$WORK/src"
cp "$HERE/src/emulator-entry.js" "$WORK/src/"
(cd "$WORK" && ./node_modules/.bin/esbuild src/emulator-entry.js --bundle --minify --format=iife \
    --global-name=Emu6502 --legal-comments=none --log-level=warning --outfile=emulator.js)
{
    echo "/* 6502.ts 1.1.4, an Atari 2600 emulator by Christian Speckner and contributors. MIT licence."
    echo "   https://github.com/6502ts/6502.ts  Bundled by landing/play/build.sh. */"
    cat "$WORK/emulator.js"
} >"$HERE/emulator.js"

echo "Collecting licences"
{
    echo "The play page bundles the following software in emulator.js."
    for dir in "$WORK"/node_modules/*/ "$WORK"/node_modules/@*/*/; do
        name=$(basename "$dir")
        case "$dir" in *esbuild*|*/.bin/*) continue ;; esac
        licence=$(ls "$dir"LICENSE* "$dir"LICENCE* "$dir"license* 2>/dev/null | head -1 || true)
        [ -n "$licence" ] || continue
        printf '\n\n==== %s ====\n\n' "$name"
        cat "$licence"
    done
} >"$HERE/THIRD-PARTY.txt"
cp "$HERE/../../docs/images/spell-caster-runes.png" "$HERE/runes.png"

# The tests need the emulator as Node modules. Leave a pointer to them if asked.
if [ "${KEEP_MODULES:-}" != "" ]; then
    rm -rf "$KEEP_MODULES"
    cp -R "$WORK/node_modules" "$KEEP_MODULES"
fi

echo "Done: $(wc -c <"$HERE/emulator.js" | tr -d ' ') bytes of emulator, $(wc -c <"$HERE/spell-caster.bin" | tr -d ' ') bytes of game"

"""Game profiles: the rules for a valid profile, and loading one for play.

tools/validate_profiles.py runs main() from here, so the validator and the
host cannot disagree about what a profile means. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

# An installed copy carries the profiles inside the package. A checkout of the
# repo keeps them in profiles/ at the top, two folders up from here.
_PACKAGED = Path(__file__).resolve().parent / "profiles"
PROFILE_DIR = _PACKAGED if _PACKAGED.is_dir() else Path(__file__).resolve().parents[2] / "profiles"

LINES = {"up", "down", "left", "right", "fire"}
OPPOSITES = [{"left", "right"}, {"up", "down"}]
ACTIONS = ("tap", "hold", "release", "sequence", "token")
MODES = {"joystick", "data"}
PORTS = {"left", "right"}
TESTED_ON = {"stella", "console"}

# Core tokens are the same in every game. Keep in step with docs/token-spec.md.
CORE_TOKENS = {
    "up": 0x01, "down": 0x02, "left": 0x03, "right": 0x04, "fire": 0x05,
    "stop": 0x06, "yes": 0x07, "no": 0x08, "start": 0x09, "pause": 0x0A,
}
GAME_TOKEN_MIN, GAME_TOKEN_MAX = 0x10, 0x7F

# Lower-case letters only. The on-device recogniser rejects digits and symbols.
PHRASE = re.compile(r"^[a-z]+( [a-z]+){0,3}$")
FILENAME = re.compile(r"^(_template|[a-z0-9]+(-[a-z0-9]+)*)\.toml$")


def check_lines(value, where: str, errors: list[str]) -> None:
    if not isinstance(value, list) or not value:
        errors.append(f"{where}: expected a list such as [\"left\"]")
        return
    unknown = [v for v in value if v not in LINES]
    if unknown:
        errors.append(f"{where}: unknown line {unknown[0]!r}, use one of {sorted(LINES)}")
    for pair in OPPOSITES:
        if pair <= set(value):
            a, b = sorted(pair)
            errors.append(f"{where}: {a} and {b} cannot be pressed together")


def check_ms(value, where: str, errors: list[str]) -> None:
    if not isinstance(value, int) or isinstance(value, bool) or not 30 <= value <= 5000:
        errors.append(f"{where}: expected a whole number of milliseconds from 30 to 5000")


def check_word(phrase: str, entry, mode: str, errors: list[str]) -> None:
    where = f"words.{phrase!r}"
    if not isinstance(entry, dict):
        errors.append(f"{where}: expected a table such as {{ tap = [\"fire\"] }}")
        return
    present = [a for a in ACTIONS if a in entry]
    if len(present) != 1:
        errors.append(f"{where}: needs exactly one of {', '.join(ACTIONS)}")
        return
    action = present[0]
    extra = set(entry) - {action, "aliases", "ms"}
    if extra:
        errors.append(f"{where}: unknown key {sorted(extra)[0]!r}")

    if mode == "data" and action != "token":
        errors.append(f"{where}: a data-mode profile only uses token")
    if mode == "joystick" and action == "token":
        errors.append(f"{where}: token only works in a data-mode profile")

    value = entry[action]
    if action in ("tap", "hold"):
        check_lines(value, where, errors)
    elif action == "release":
        if value != "all":
            check_lines(value, where, errors)
    elif action == "sequence":
        if not isinstance(value, list) or not value:
            errors.append(f"{where}: sequence needs a list of steps")
        else:
            for i, step in enumerate(value):
                step_where = f"{where} step {i + 1}"
                if not isinstance(step, dict):
                    errors.append(f"{step_where}: expected a table")
                elif set(step) == {"wait"}:
                    check_ms(step["wait"], step_where, errors)
                elif set(step) == {"press", "ms"}:
                    check_lines(step["press"], step_where, errors)
                    check_ms(step["ms"], step_where, errors)
                else:
                    errors.append(f"{step_where}: use {{ press = [...], ms = 150 }} or {{ wait = 100 }}")
    elif action == "token":
        if not isinstance(value, int) or isinstance(value, bool):
            errors.append(f"{where}: token must be a number such as 0x10")
        elif phrase in CORE_TOKENS:
            if value != CORE_TOKENS[phrase]:
                errors.append(f"{where}: this is a core word, its token is 0x{CORE_TOKENS[phrase]:02X}")
        elif not GAME_TOKEN_MIN <= value <= GAME_TOKEN_MAX:
            errors.append(f"{where}: game tokens run from 0x10 to 0x7F")

    if "ms" in entry:
        if action != "tap":
            errors.append(f"{where}: ms only applies to tap")
        else:
            check_ms(entry["ms"], where, errors)


def validate(path: Path) -> tuple[dict | None, list[str]]:
    errors: list[str] = []
    if not FILENAME.match(path.name):
        errors.append("file name must be lower case with hyphens, such as space-invaders.toml")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        return None, errors + [f"not valid TOML: {exc}"]

    game = data.get("game", {})
    if not isinstance(game.get("title"), str) or not game.get("title", "").strip():
        errors.append("game.title is missing")
    if "year" in game and not (isinstance(game["year"], int) and 1977 <= game["year"] <= 2100):
        errors.append("game.year should be a year such as 1982")

    profile = data.get("profile", {})
    if not isinstance(profile.get("author"), str) or not profile.get("author", "").strip():
        errors.append("profile.author is missing")
    mode = profile.get("mode")
    if mode not in MODES:
        errors.append("profile.mode must be \"joystick\" or \"data\"")
    if profile.get("port", "left") not in PORTS:
        errors.append("profile.port must be \"left\" or \"right\"")
    tested = profile.get("tested_on", [])
    if not isinstance(tested, list) or set(tested) - TESTED_ON:
        errors.append(f"profile.tested_on may contain {sorted(TESTED_ON)}")

    if "tap_ms" in data.get("defaults", {}):
        check_ms(data["defaults"]["tap_ms"], "defaults.tap_ms", errors)

    words = data.get("words")
    if not isinstance(words, dict) or not words:
        return data, errors + ["no [words] section, or it is empty"]

    seen: dict[str, str] = {}
    tokens: dict[int, str] = {}
    holds = releases = False
    for phrase, entry in words.items():
        check_word(phrase, entry, mode, errors)
        if not isinstance(entry, dict):
            continue
        holds = holds or "hold" in entry
        releases = releases or "release" in entry
        aliases = entry.get("aliases", [])
        if not isinstance(aliases, list):
            errors.append(f"words.{phrase!r}: aliases must be a list")
            aliases = []
        for spoken in [phrase, *aliases]:
            if not isinstance(spoken, str) or not PHRASE.match(spoken):
                errors.append(f"{spoken!r}: use one to four words, lower-case letters only")
            elif spoken in seen:
                errors.append(f"{spoken!r} is used for both {seen[spoken]!r} and {phrase!r}")
            else:
                seen[spoken] = phrase
        token = entry.get("token")
        if isinstance(token, int) and not isinstance(token, bool):
            if token in tokens:
                errors.append(f"token 0x{token:02X} is used for both {tokens[token]!r} and {phrase!r}")
            tokens[token] = phrase

    if holds and not releases:
        errors.append("a word uses hold but nothing uses release, so the player could never stop. Add a stop word.")
    return data, errors


@dataclass
class Profile:
    """A validated profile, ready to play."""

    name: str
    title: str
    mode: str
    port: str
    tap_ms: int
    # What the player says, mapped to the word entry it triggers. Includes aliases.
    spoken: dict[str, dict] = field(default_factory=dict)

    @property
    def phrases(self) -> list[str]:
        return sorted(self.spoken)


class ProfileError(ValueError):
    pass


def load(name_or_path: str | Path) -> Profile:
    """Load a profile by name ("pitfall") or by path. Raises ProfileError if it is not valid."""
    path = Path(name_or_path)
    if path.suffix != ".toml":
        path = PROFILE_DIR / f"{name_or_path}.toml"
    if not path.is_file():
        known = ", ".join(sorted(p.stem for p in profile_paths(PROFILE_DIR) if p.stem != "_template"))
        raise ProfileError(f"no profile at {path}. Known profiles: {known}")
    data, errors = validate(path)
    if errors:
        raise ProfileError(f"{path.name} is not valid:\n  " + "\n  ".join(errors))
    profile = Profile(
        name=path.stem,
        title=data["game"]["title"],
        mode=data["profile"]["mode"],
        port=data["profile"].get("port", "left"),
        tap_ms=data.get("defaults", {}).get("tap_ms", 150),
    )
    for phrase, entry in data["words"].items():
        for said in [phrase, *entry.get("aliases", [])]:
            profile.spoken[said] = entry
    return profile


def profile_paths(directory: Path) -> list[Path]:
    # macOS leaves "._name" shadow files on exFAT drives. They are not profiles.
    return sorted(p for p in directory.glob("*.toml") if not p.name.startswith("._"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Check every game profile and optionally bundle them as JSON.")
    parser.add_argument("--dir", type=Path, default=PROFILE_DIR)
    parser.add_argument("--bundle", type=Path, help="write all valid profiles to this JSON file")
    args = parser.parse_args()

    paths = profile_paths(args.dir)
    if not paths:
        print(f"no profiles found in {args.dir}")
        return 1

    bundle: dict[str, dict] = {}
    failed = 0
    for path in paths:
        data, errors = validate(path)
        if errors:
            failed += 1
            print(f"FAIL {path.name}")
            for error in errors:
                print(f"     {error}")
        else:
            print(f"ok   {path.name}")
            if path.stem != "_template":
                bundle[path.stem] = data

    print(f"\n{len(paths) - failed} of {len(paths)} profiles pass")
    if failed:
        return 1
    if args.bundle:
        args.bundle.parent.mkdir(parents=True, exist_ok=True)
        args.bundle.write_text(json.dumps(bundle, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {args.bundle}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

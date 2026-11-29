#!/usr/bin/env python3
"""Check every game profile in profiles/ and optionally bundle them as JSON.

    python3 tools/validate_profiles.py
    python3 tools/validate_profiles.py --bundle dist/profiles.json

Needs Python 3.11 or newer. No other packages.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "host"))

from heystella.profiles import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())

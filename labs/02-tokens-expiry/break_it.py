#!/usr/bin/env python3
"""Break the portal the way Lab 02 describes: the expiry
is no longer verified, so expired tokens are accepted as
if they were fresh.

Run from the repo root:

    python labs/02-tokens-expiry/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-expiry-check",
        "gatehouse/tokens.py",
        """    verify_exp = True
""",
        """    verify_exp = False  # expired tokens are accepted: the expiry is never checked
""",
    ),
]


def apply(direction: str, root: Path, names: list[str] | None = None) -> None:
    apply_replacements(root, REPLACEMENTS, direction, names)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=repo_root())
    parser.add_argument("--names", nargs="*", default=None)
    args = parser.parse_args()
    apply("break", args.root, args.names)


if __name__ == "__main__":
    main()

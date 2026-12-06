#!/usr/bin/env python3
"""Fix the portal the way the capstone describes: apply
all five fixes — one from each of Labs 02, 03, 04, 05,
and 06.

Run from the repo root:

    python capstone/fix_it.py
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "labs"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _common import repo_root
from break_it import apply


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=repo_root())
    parser.add_argument("--names", nargs="*", default=None)
    args = parser.parse_args()
    apply("fix", args.root, args.names)


if __name__ == "__main__":
    main()

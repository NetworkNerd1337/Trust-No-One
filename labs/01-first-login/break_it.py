#!/usr/bin/env python3
"""Break the portal the way Lab 01 describes: the callback
stops checking the state, so any callback is accepted —
including one an attacker forged.

Run from the repo root:

    python labs/01-first-login/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-state-check",
        "gatehouse/api.py",
        """        if body.state not in request.app.state.login_states:
            return _envelope(
                400,
                "invalid_state",
                "The state does not match a login this portal started",
            )
        request.app.state.login_states.discard(body.state)
""",
        """        # The state is never checked: any callback is accepted.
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

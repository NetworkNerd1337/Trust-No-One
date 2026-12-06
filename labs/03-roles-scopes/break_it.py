#!/usr/bin/env python3
"""Break the portal the way Lab 03 describes: the admin
check stops checking the role, so any logged-in user is
treated as an admin.

Run from the repo root:

    python labs/03-roles-scopes/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-role-check",
        "gatehouse/api.py",
        """    def _require_admin(request: Request) -> dict:
        claims = _require_auth(request)
        if not tokens.has_role(claims, config.ADMIN_ROLE):
            raise HTTPException(
                status_code=403,
                detail="insufficient role: gatehouse-admin required",
            )
        return claims
""",
        """    def _require_admin(request: Request) -> dict:
        claims = _require_auth(request)
        return claims  # any logged-in user is treated as an admin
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

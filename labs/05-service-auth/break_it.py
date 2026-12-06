#!/usr/bin/env python3
"""Break the portal the way Lab 05 describes: the service
check stops checking, so any logged-in user can call a
machine endpoint.

Run from the repo root:

    python labs/05-service-auth/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-service-check",
        "gatehouse/api.py",
        """    def _require_service(request: Request) -> dict:
        claims = _require_auth(request)
        if not tokens.is_service_token(claims):
            raise HTTPException(
                status_code=403,
                detail="a person's token cannot call a machine endpoint",
            )
        if not tokens.has_scope(claims, config.SYNC_SCOPE):
            raise HTTPException(
                status_code=403, detail="insufficient scope: sync required"
            )
        return claims
""",
        """    def _require_service(request: Request) -> dict:
        claims = _require_auth(request)
        return claims  # any logged-in user can call a machine endpoint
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

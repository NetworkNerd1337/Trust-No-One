#!/usr/bin/env python3
"""Break the portal the way Lab 06 describes: the logout
stops revoking anything, so the old tokens keep working
until they expire on their own.

Run from the repo root:

    python labs/06-sessions-logout/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
    (
        "no-logout-revocation",
        "gatehouse/api.py",
        """        # Logout revokes everything this login issued: the
        # refresh token, the access token's id (on the API's
        # own revocation list), and the session at the IdP.
        # Skip any of those and the old token keeps working.
        if body.refresh_token:
            try:
                idp_client.revoke_token(body.refresh_token)
            except (tokens.TokenError, IdentityError):
                pass
        if access_claims is not None:
            app.state.denylist.revoke(access_claims["jti"])
        if username is not None:
            idp_client.end_session(username)
""",
        """        # Logout revokes nothing: the tokens keep working
        # until they expire on their own.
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

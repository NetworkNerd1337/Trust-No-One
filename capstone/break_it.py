#!/usr/bin/env python3
"""Break the portal the way the capstone describes: five
bugs at once — one from each of Labs 02, 03, 04, 05, and
06.

Run from the repo root:

    python capstone/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "labs"))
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
    (
        "hardcoded-secret",
        "gatehouse/api.py",
        """    # The database password comes from Vault, never from the
    # code. The app reads the one secret its policy allows
    # (Lab 04).
    db_secret = vault_client.read_secret(
        config.VAULT_DB_SECRET_PATH, token=vault_token
    )
    if db_secret is None:
        raise RuntimeError(
            f"Vault has no secret at {config.VAULT_DB_SECRET_PATH}"
        )
    app.state.db_password = db_secret["password"]
""",
        """    # The database password is hardcoded in the code.
    app.state.db_password = "db-demo-password"
""",
    ),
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

#!/usr/bin/env python3
"""Break the portal the way Lab 04 describes: the app stops
reading the database password from Vault and uses a
hardcoded one instead — so rotating the secret in Vault
changes nothing.

Run from the repo root:

    python labs/04-secrets-vault/break_it.py

Put it back with fix_it.py in the same folder.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import apply_replacements, repo_root

REPLACEMENTS = [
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

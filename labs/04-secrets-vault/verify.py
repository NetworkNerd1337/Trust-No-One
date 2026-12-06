#!/usr/bin/env python3
"""Check the portal behaves the way Lab 04 needs it to.

The secret is rotated in Vault before the app starts.
The portal must show the rotated value, and the code must
contain no hardcoded database password.

Run from the repo root:

    python labs/04-secrets-vault/verify.py

Exit code 0 means every check passed.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    args = parser.parse_args()
    sys.path.insert(0, str(args.root))

    from fastapi.testclient import TestClient

    from gatehouse import config
    from gatehouse.api import create_app
    from gatehouse.identity import FakeIdP
    from gatehouse.vault import FakeVault

    results: list[bool] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append(ok)
        line = f"[{'PASS' if ok else 'FAIL'}] {name}"
        if detail and not ok:
            line += f" — {detail}"
        print(line)

    # Rotate the secret first — the way you would after a
    # leak — then start the app. A portal that reads from
    # Vault shows the rotated value; one with a hardcoded
    # password shows the old one.
    vault = FakeVault()
    vault.write_secret(
        config.VAULT_DB_SECRET_PATH,
        {"password": "db-rotated-password", "host": "gatehouse-db", "port": "5432"},
        config.FAKE_VAULT_ROOT_TOKEN,
    )
    idp = FakeIdP()
    client = TestClient(create_app(idp=idp, vault=vault))
    bob = idp.token_for("bob")

    resp = client.get(
        "/admin/secrets", headers={"Authorization": f"Bearer {bob}"}
    )
    check(
        "the portal shows the rotated password from Vault",
        resp.status_code == 200
        and resp.json().get("db_password") == "db-rotated-password",
        f"got {resp.status_code} {resp.text[:120]}",
    )
    check(
        "the portal says the password came from Vault",
        resp.status_code == 200 and resp.json().get("source") == "vault",
        f"got {resp.status_code} {resp.text[:120]}",
    )

    api_text = (args.root / "gatehouse" / "api.py").read_text(encoding="utf-8")
    check(
        "the code contains no hardcoded database password",
        "db-demo-password" not in api_text
        and "db-rotated-password" not in api_text,
        "a database password literal is sitting in gatehouse/api.py",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Check the portal behaves the way Lab 02 needs it to.

A fresh token must answer /me. An already-expired token
must be refused. A token with a tampered signature must be
refused. A token from another issuer must be refused.

Run from the repo root:

    python labs/02-tokens-expiry/verify.py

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

    import jwt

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

    idp = FakeIdP()
    client = TestClient(create_app(idp=idp, vault=FakeVault()))

    fresh = idp.token_for("alice")
    resp = client.get("/me", headers={"Authorization": f"Bearer {fresh}"})
    check(
        "a fresh token answers /me",
        resp.status_code == 200 and resp.json().get("username") == "alice",
        f"got {resp.status_code} {resp.text[:120]}",
    )

    expired = idp.token_for("alice", expires_in=-10)
    resp = client.get("/me", headers={"Authorization": f"Bearer {expired}"})
    check(
        "an expired token is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    tampered = fresh[:-2] + ("aa" if fresh[-2:] != "aa" else "bb")
    resp = client.get("/me", headers={"Authorization": f"Bearer {tampered}"})
    check(
        "a token with a tampered signature is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    foreign = jwt.encode(
        {
            "iss": "http://another-idp.example/realms/gatehouse",
            "sub": "user-alice",
            "aud": "gatehouse-web",
            "azp": "gatehouse-web",
            "exp": 9999999999,
            "iat": 1000000000,
            "typ": "Bearer",
            "jti": "foreign-token",
            "session_state": "foreign-session",
            "realm_access": {"roles": ["employee"]},
            "scope": "openid",
            "preferred_username": "alice",
        },
        config.FAKE_SIGNING_KEY,
        algorithm="HS256",
    )
    resp = client.get("/me", headers={"Authorization": f"Bearer {foreign}"})
    check(
        "a token from another issuer is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    resp = client.get("/me")
    check(
        "no token at all is refused",
        resp.status_code == 401,
        f"got {resp.status_code}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

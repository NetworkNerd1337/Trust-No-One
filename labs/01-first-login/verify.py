#!/usr/bin/env python3
"""Check the portal behaves the way Lab 01 needs it to.

A login URL must name the realm and the client. A callback
with the state the portal issued must return tokens. A
callback with a forged state must be refused. A code used
twice must be rejected.

Run from the repo root:

    python labs/01-first-login/verify.py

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
    redirect = "http://127.0.0.1:8000/auth/callback"

    resp = client.get(
        "/auth/login-url",
        params={"redirect_uri": redirect, "state": "good-state"},
    )
    url = resp.json().get("authorization_url", "")
    check(
        "the login URL names the realm and the client",
        resp.status_code == 200
        and "gatehouse" in url
        and "gatehouse-web" in url
        and "state=good-state" in url,
        f"got {resp.status_code} {url[:120]}",
    )

    code = idp.issue_code("gatehouse-web", "alice", redirect)
    resp = client.post(
        "/auth/callback",
        json={"code": code, "state": "good-state", "redirect_uri": redirect},
    )
    check(
        "a callback with the issued state returns tokens",
        resp.status_code == 200 and "access_token" in resp.json(),
        f"got {resp.status_code} {resp.text[:120]}",
    )

    code = idp.issue_code("gatehouse-web", "alice", redirect)
    resp = client.post(
        "/auth/callback",
        json={"code": code, "state": "forged-state", "redirect_uri": redirect},
    )
    check(
        "a callback with a forged state is refused",
        resp.status_code == 400
        and resp.json().get("error", {}).get("code") == "invalid_state",
        f"got {resp.status_code} {resp.text[:120]}",
    )

    client.get(
        "/auth/login-url",
        params={"redirect_uri": redirect, "state": "reuse-state"},
    )
    code = idp.issue_code("gatehouse-web", "alice", redirect)
    first = client.post(
        "/auth/callback",
        json={"code": code, "state": "reuse-state", "redirect_uri": redirect},
    )
    # Re-issue the state so the second callback gets past the
    # state check and reaches the code exchange — the code
    # itself must be what fails.
    client.get(
        "/auth/login-url",
        params={"redirect_uri": redirect, "state": "reuse-state"},
    )
    second = client.post(
        "/auth/callback",
        json={"code": code, "state": "reuse-state", "redirect_uri": redirect},
    )
    check(
        "a code used twice is rejected the second time",
        first.status_code == 200 and second.status_code == 400,
        f"got {first.status_code} then {second.status_code}",
    )

    if all(results):
        print("All checks passed.")
        return 0
    print(f"{results.count(False)} check(s) failed.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Talking to Vault, and a small in-memory stand-in for it.

The real path is Vault's HTTP API through `hvac`: the app
logs in with its AppRole identity (a role id plus a secret
id — a machine's username and password), gets a token bound
to a policy, and reads the secrets that policy allows.
`RealVault` is that client, and it re-logs in once if Vault
answers 403 — a token can die under you, and the honest
response is to log in again, not to crash.

The stand-in is `FakeVault`. It implements the same shape —
KV version 2 secrets, AppRole login, policy-checked reads
and writes, token expiry, revocation — so the API code, the
lab verify scripts, and the test suite can run without
Vault. A lab that needs the live stack says so in its
README; everything else runs against the fake.

The fake models the Vault behaviours the labs teach, and no
others:

- policies: a token can only read the paths its policy
  allows. The API's policy allows `secret/data/gatehouse/*`
  and nothing else; the root token allows everything.
- leases: tokens expire. An expired token reads nothing.
- AppRole: a role id plus a secret id trades for a token
  with the role's policies. A wrong secret id gets nothing.
- revocation: a revoked token reads nothing, immediately.
- versions: every write bumps the version, the way KV v2
  keeps history. Reading always returns the latest version.

The fake is a teaching model, not a secrets store. It does
not do dynamic secrets, transit encryption, or unsealing —
the live Vault does, and Lab 04's README points at the
pieces the fake leaves out.
"""

import time

import hvac

from . import config


class VaultError(Exception):
    """Vault refused a request."""


class FakeVault:
    """An in-memory Vault that speaks the labs' slice of the API."""

    def __init__(self, seed: bool = True):
        self._secrets: dict[str, dict] = {}
        self._versions: dict[str, int] = {}
        self._tokens: dict[str, dict] = {}
        self._policies: dict[str, list[str]] = {
            "gatehouse-api": ["secret/data/gatehouse/"],
            "root": [""],
        }
        self._approles: dict[str, dict] = {
            config.FAKE_VAULT_ROLE_ID: {
                "secret_id": config.FAKE_VAULT_SECRET_ID,
                "policies": ["gatehouse-api"],
                "ttl": 3600,
            }
        }
        if seed:
            for path, data in config.FAKE_VAULT_SECRETS.items():
                self._secrets[path] = dict(data)
                self._versions[path] = 1
            self._tokens[config.FAKE_VAULT_ROOT_TOKEN] = {
                "policies": ["root"],
                "expires_at": time.time() + 3600,
            }

    # -- tokens ----------------------------------------------------------------

    def _new_token(self, policies: list[str], ttl: int = 3600) -> str:
        import uuid

        token = f"hvs.{uuid.uuid4().hex}"
        self._tokens[token] = {
            "policies": list(policies),
            "expires_at": time.time() + ttl,
        }
        return token

    def _check_token(self, token: str) -> list[str]:
        """The policies a token carries, or an error if the
        token is unknown or expired."""
        record = self._tokens.get(token)
        if record is None:
            raise VaultError("permission denied: unknown token")
        if record["expires_at"] < time.time():
            raise VaultError("permission denied: token expired")
        return record["policies"]

    def _allowed(self, token: str, path: str) -> bool:
        policies = self._check_token(token)
        return any(path.startswith(prefix) for policy in policies for prefix in self._policies.get(policy, []))

    # -- auth ------------------------------------------------------------------

    def login_approle(self, role_id: str, secret_id: str) -> str:
        """Trade a role id and a secret id for a token. A
        machine's login: no username, no password, just two
        halves of one credential — and the role id alone is
        useless without the secret id."""
        role = self._approles.get(role_id)
        if role is None:
            raise VaultError("permission denied: unknown role id")
        if role["secret_id"] != secret_id:
            raise VaultError("permission denied: bad secret id")
        return self._new_token(role["policies"], ttl=role["ttl"])

    def login_root(self, token: str) -> str:
        """The root token is already a token — this just
        proves it is valid."""
        self._check_token(token)
        return token

    def revoke_token(self, token: str) -> None:
        """A revoked token reads nothing, immediately."""
        self._tokens.pop(token, None)

    def lookup_token(self, token: str) -> dict | None:
        record = self._tokens.get(token)
        if record is None or record["expires_at"] < time.time():
            return None
        return {
            "policies": list(record["policies"]),
            "ttl": max(0, int(record["expires_at"] - time.time())),
        }

    # -- secrets -----------------------------------------------------------------

    def read_secret(self, path: str, token: str) -> dict | None:
        """Read a KV v2 secret. Returns the data, or None
        when the path does not exist. A token without the
        policy for the path gets an error, not an empty
        answer — Vault does not tell you whether a secret
        you cannot see exists."""
        if not self._allowed(token, path):
            raise VaultError(f"permission denied: no policy for {path}")
        data = self._secrets.get(path)
        return dict(data) if data is not None else None

    def write_secret(self, path: str, data: dict, token: str) -> None:
        if not self._allowed(token, path):
            raise VaultError(f"permission denied: no policy for {path}")
        self._secrets[path] = dict(data)
        self._versions[path] = self._versions.get(path, 0) + 1

    def delete_secret(self, path: str, token: str) -> None:
        if not self._allowed(token, path):
            raise VaultError(f"permission denied: no policy for {path}")
        self._secrets.pop(path, None)

    def secret_version(self, path: str) -> int:
        return self._versions.get(path, 0)


class RealVault:
    """The Vault client: hvac, AppRole login, one retry.

    The app never holds the root token. It logs in with its
    AppRole identity and gets a token bound to the
    gatehouse-api policy — read-only on the gatehouse
    secrets, nothing else. If a read is refused, the token
    may have expired: log in once more and retry, and only
    then fail.
    """

    def __init__(
        self,
        addr: str | None = None,
        role_id: str | None = None,
        secret_id: str | None = None,
        max_wait_seconds: int = 120,
    ):
        self.addr = (addr or config.VAULT_ADDR).rstrip("/")
        self.role_id = role_id or config.VAULT_ROLE_ID
        self.secret_id = secret_id or config.VAULT_SECRET_ID
        self._client: hvac.Client | None = None
        self._wait_for_vault(max_wait_seconds)
        self._login()

    # -- startup --------------------------------------------------------------------

    def _wait_for_vault(self, max_wait_seconds: int) -> None:
        """Poll the health endpoint until Vault answers. Dev
        mode starts fast, but the check costs nothing and
        the error it prevents — a race at startup — is the
        kind that wastes an hour."""
        import requests

        deadline = time.time() + max_wait_seconds
        last_error: Exception | None = None
        while time.time() < deadline:
            try:
                resp = requests.get(
                    f"{self.addr}/v1/sys/health", timeout=5
                )
                if resp.status_code == 200:
                    return
                last_error = VaultError(
                    f"health answered {resp.status_code}"
                )
            except requests.RequestException as exc:
                last_error = exc
            time.sleep(2)
        raise VaultError(
            f"Vault did not answer at {self.addr} within "
            f"{max_wait_seconds}s: {last_error}"
        )

    def _login(self) -> None:
        client = hvac.Client(url=self.addr)
        try:
            client.auth.approle.login(
                role_id=self.role_id, secret_id=self.secret_id
            )
        except Exception as exc:
            raise VaultError(f"AppRole login failed: {exc}") from exc
        if not client.is_authenticated():
            raise VaultError("AppRole login failed: not authenticated")
        self._client = client

    def login_approle(self, role_id: str, secret_id: str) -> str:
        """Trade a role id and a secret id for a token. The
        app logs in this way at startup; the token the login
        returns is the one later reads are charged to."""
        self.role_id = role_id
        self.secret_id = secret_id
        self._login()
        return self._client.token

    @staticmethod
    def _split(path: str) -> tuple[str, str]:
        """'secret/data/gatehouse/db' -> ('secret', 'gatehouse/db')."""
        parts = path.split("/")
        if len(parts) < 3 or parts[1] != "data":
            raise VaultError(f"not a KV v2 path: {path}")
        return parts[0], "/".join(parts[2:])

    # -- secrets -----------------------------------------------------------------

    def read_secret(self, path: str, token: str | None = None) -> dict | None:
        """Read a KV v2 secret. The token argument is part
        of the shared interface with the stand-in; the real
        client uses the token its AppRole login returned."""
        mount, secret_path = self._split(path)
        for attempt in range(2):
            try:
                result = self._client.secrets.kv.v2.read_secret_version(
                    mount_point=mount, path=secret_path
                )
            except hvac.exceptions.Forbidden:
                if attempt == 0:
                    self._login()
                    continue
                raise VaultError(
                    f"permission denied reading {path}"
                ) from None
            except hvac.exceptions.InvalidPath:
                return None
            if result is None:
                return None
            return dict(result["data"]["data"])
        raise VaultError(f"could not read {path}")

    def write_secret(self, path: str, data: dict, token: str | None = None) -> None:
        mount, secret_path = self._split(path)
        self._client.secrets.kv.v2.create_or_update_secret(
            mount_point=mount, path=secret_path, secret=data
        )

    def revoke_token(self, token: str) -> None:
        self._client.auth.token.revoke(token)

    def lookup_token(self, token: str) -> dict | None:
        try:
            result = self._client.auth.token.lookup(token)
        except hvac.exceptions.Forbidden:
            return None
        data = result["data"]
        return {
            "policies": data.get("policies", []),
            "ttl": data.get("ttl", 0),
        }

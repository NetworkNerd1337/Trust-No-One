"""Shared fixtures: a fake identity provider, a fake vault,
and an API client pointed at both.
"""

import pytest
from fastapi.testclient import TestClient

from gatehouse.api import create_app
from gatehouse.identity import FakeIdP
from gatehouse.vault import FakeVault


@pytest.fixture()
def idp():
    """A fresh in-memory identity provider."""
    return FakeIdP()


@pytest.fixture()
def vault():
    """A fresh in-memory vault, seeded with the demo secrets."""
    return FakeVault()


@pytest.fixture()
def client(idp, vault):
    """An API client pointed at the fake IdP and vault."""
    return TestClient(create_app(idp=idp, vault=vault))


@pytest.fixture()
def alice_token(idp):
    """An access token for Alice, the ordinary employee."""
    return idp.token_for("alice")


@pytest.fixture()
def bob_token(idp):
    """An access token for Bob, the admin."""
    return idp.token_for("bob")


@pytest.fixture()
def service_token(idp):
    """A service token with the sync scope."""
    return idp.service_token_for(scope="sync")

#!/usr/bin/env python3
"""Configuration for Gatehouse.

Every value here is a demo value for a lab stack on a laptop.
Nothing in this file is a real secret: the Keycloak and Vault
passwords below are the same throwaway demo credentials the
seed scripts use, and the signing key is only ever used by
the in-memory stand-in IdP. Lab 04 is about exactly this
distinction — a value that lives in the code is not a secret,
no matter how random it looks — and the one real secret the
app needs (the database password) comes from Vault, not
from here.
"""

import os

# --- the portal itself ------------------------------------------------

VERSION = "1.0.0"
REALM = "gatehouse"
WEB_CLIENT_ID = "gatehouse-web"
SERVICE_CLIENT_ID = "gatehouse-service"
SERVICE_CLIENT_SECRET = "service-demo-secret"
SYNC_SCOPE = "sync"
ADMIN_ROLE = "gatehouse-admin"
EMPLOYEE_ROLE = "employee"

# --- Keycloak ----------------------------------------------------------

KEYCLOAK_URL = os.environ.get("KEYCLOAK_URL", "http://127.0.0.1:8080")
KEYCLOAK_REALM = os.environ.get("KEYCLOAK_REALM", REALM)
KEYCLOAK_ISSUER = f"{KEYCLOAK_URL}/realms/{KEYCLOAK_REALM}"

# --- Vault -------------------------------------------------------------

VAULT_ADDR = os.environ.get("VAULT_ADDR", "http://127.0.0.1:8200")
VAULT_ROLE_ID = os.environ.get("VAULT_ROLE_ID", "gatehouse-api-role")
VAULT_SECRET_ID = os.environ.get("VAULT_SECRET_ID", "gatehouse-api-secret-demo")
VAULT_DB_SECRET_PATH = "secret/data/gatehouse/db"

# --- which backend the app talks to ------------------------------------
# "fake" runs the in-memory stand-ins (no Docker needed: the
# tests and the verify scripts use this). "keycloak"/"vault"
# talk to the live stack from docker-compose.yml.
IDP_BACKEND = os.environ.get("GATEHOUSE_IDP", "fake")
VAULT_BACKEND = os.environ.get("GATEHOUSE_VAULT", "fake")

# --- the demo users ------------------------------------------------------
# Demo-only passwords, the same ones the Keycloak realm import
# seeds. They are in the repo on purpose so a learner can log
# in; they protect nothing real.
DEMO_USERS = {
    "alice": {
        "password": "alice-demo",
        "name": "Alice Anderson",
        "email": "alice@gatehouse.local",
        "roles": ["employee"],
    },
    "bob": {
        "password": "bob-demo",
        "name": "Bob Baker",
        "email": "bob@gatehouse.local",
        "roles": ["employee", "gatehouse-admin"],
    },
    "carol": {
        "password": "carol-demo",
        "name": "Carol Chen",
        "email": "carol@gatehouse.local",
        "roles": ["employee"],
    },
}

# --- the stand-in IdP's signing key --------------------------------------
# HS256, demo-only, at least 32 bytes so PyJWT does not warn
# about a short key. The live stack uses Keycloak's RS256 keys
# instead; this key is never used against real Keycloak.
FAKE_SIGNING_KEY = "gatehouse-demo-signing-key-32-bytes-long!"

# --- the stand-in Vault's seed secrets -----------------------------------
# Demo-only values, the same ones vault/seed.sh writes into
# the live Vault. The database password is the one secret the
# app reads from Vault (Lab 04).
FAKE_VAULT_SECRETS = {
    "secret/data/gatehouse/db": {
        "password": "db-demo-password",
        "host": "gatehouse-db",
        "port": "5432",
    },
    "secret/data/gatehouse/api": {
        "key": "api-demo-key",
    },
}
FAKE_VAULT_ROOT_TOKEN = "root-demo-token"
FAKE_VAULT_ROLE_ID = "gatehouse-api-role"
FAKE_VAULT_SECRET_ID = "gatehouse-api-secret-demo"

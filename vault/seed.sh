#!/bin/sh
# Seed the demo Vault: the secrets and the AppRole identity
# the Gatehouse API logs in with.
#
# Runs once per stack start, after Vault is healthy. Vault
# dev mode forgets everything on restart, so this script is
# the reason the demo secrets come back. Every credential
# here is a throwaway demo value for a lab on a laptop.
set -eu

# Wait for Vault to answer (the healthcheck already passed,
# but a poll costs nothing and a race costs an hour).
for _ in $(seq 1 30); do
  if vault status -address="$VAULT_ADDR" >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

# The API's policy: read-only on the gatehouse secrets.
vault policy write gatehouse-api - <<'EOF'
path "secret/data/gatehouse/*" {
  capabilities = ["read"]
}
EOF

# The AppRole the API logs in with: a fixed role id and
# secret id, so the API container can know them from its
# environment. In real life the secret id is generated and
# delivered securely; here it is a demo value on purpose.
vault auth enable approle >/dev/null
vault write auth/approle/role/gatehouse-api \
  role_id="gatehouse-api-role" \
  token_policies="gatehouse-api" \
  token_ttl="1h" \
  >/dev/null
vault write auth/approle/role/gatehouse-api/secret-id \
  secret_id="gatehouse-api-secret-demo" \
  >/dev/null

# The secrets. The database password is the one the API
# reads at startup (Lab 04); the API key is there so the
# policy has more than one secret to protect.
vault kv put secret/gatehouse/db \
  password="db-demo-password" \
  host="gatehouse-db" \
  port="5432" \
  >/dev/null
vault kv put secret/gatehouse/api \
  key="api-demo-key" \
  >/dev/null

echo "Vault seeded."

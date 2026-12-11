#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1

# Idempotently creates or updates `wattprint-account-admin` on the running Keycloak realm
# without re-importing the realm. Never echoes any secret.
#
# Usage:
#   ACCOUNT_ADMIN_CLIENT_SECRET=... bash keycloak/scripts/account-admin-client.sh
#   bash keycloak/scripts/account-admin-client.sh --write-env   # generate & store in .env if unset
#   bash keycloak/scripts/account-admin-client.sh --check       # inspect client, roles, basic mappers

CHECK_ONLY=0
WRITE_ENV=0
for arg in "$@"; do
  case "$arg" in
    --check) CHECK_ONLY=1 ;;
    --write-env) WRITE_ENV=1 ;;
    *)
      echo "Unknown flag: $arg" >&2
      exit 2
      ;;
  esac
done

ENV_FILE="${ENV_FILE:-.env}"

read_env_var() {
  local name="$1"
  if [[ -f "$ENV_FILE" ]]; then
    awk -F= -v k="$name" '$1 == k { sub(/^[^=]*=/, ""); gsub(/\r$/, ""); v=$0 } END { print v }' "$ENV_FILE"
  fi
}

if [[ -z "${KEYCLOAK_ADMIN_PASSWORD:-}" ]]; then
  KEYCLOAK_ADMIN_PASSWORD="$(read_env_var KEYCLOAK_ADMIN_PASSWORD)"
fi
KEYCLOAK_ADMIN_PASSWORD="${KEYCLOAK_ADMIN_PASSWORD:-demo-keycloak-admin-pw}"

# before any compose call: the prod overlay refuses every command while the secret is unset
if ! PY_BIN="$(command -v python3 || command -v python)"; then
  echo "Python is required to encode the account admin client JSON." >&2
  exit 1
fi

if [[ -z "${ACCOUNT_ADMIN_CLIENT_SECRET:-}" && "$WRITE_ENV" -eq 1 ]]; then
  ACCOUNT_ADMIN_CLIENT_SECRET="$(read_env_var ACCOUNT_ADMIN_CLIENT_SECRET)"
  if [[ -z "$ACCOUNT_ADMIN_CLIENT_SECRET" ]]; then
    if command -v openssl >/dev/null 2>&1; then
      ACCOUNT_ADMIN_CLIENT_SECRET="$(openssl rand -hex 32)"
    else
      ACCOUNT_ADMIN_CLIENT_SECRET="$("$PY_BIN" -c 'import secrets; print(secrets.token_hex(32))')"
    fi
    if [[ -f "$ENV_FILE" ]] && grep -q '^ACCOUNT_ADMIN_CLIENT_SECRET=' "$ENV_FILE"; then
      tmp_env="${ENV_FILE}.tmp.$$"
      ACCOUNT_ADMIN_CLIENT_SECRET="$ACCOUNT_ADMIN_CLIENT_SECRET" awk '
        /^ACCOUNT_ADMIN_CLIENT_SECRET=/ { print "ACCOUNT_ADMIN_CLIENT_SECRET=" ENVIRON["ACCOUNT_ADMIN_CLIENT_SECRET"]; next }
        { print }
      ' "$ENV_FILE" > "$tmp_env"
      mv "$tmp_env" "$ENV_FILE"
    else
      printf '\nACCOUNT_ADMIN_CLIENT_SECRET=%s\n' "$ACCOUNT_ADMIN_CLIENT_SECRET" >> "$ENV_FILE"
    fi
    echo "Stored generated ACCOUNT_ADMIN_CLIENT_SECRET in ${ENV_FILE}."
  fi
fi

kcadm() {
  docker compose exec -T keycloak /opt/keycloak/bin/kcadm.sh "$@"
}

kcadm config credentials \
  --server http://localhost:11095 \
  --realm master \
  --user admin \
  --password "$KEYCLOAK_ADMIN_PASSWORD" >/dev/null

if [[ "$CHECK_ONLY" -eq 1 ]]; then
  echo "=== Client: wattprint-account-admin ==="
  kcadm get clients -r wattprint -q clientId=wattprint-account-admin \
    --fields id,clientId,enabled,publicClient,serviceAccountsEnabled,standardFlowEnabled,directAccessGrantsEnabled
  echo "=== Service account realm-management roles ==="
  kcadm get-roles -r wattprint \
    --uusername service-account-wattprint-account-admin \
    --cclientid realm-management || true
  echo "=== Client scope 'basic' mappers ==="
  SCOPE_ID="$(kcadm get client-scopes -r wattprint --fields id,name \
    | tr -d '\r' \
    | awk '
        /"id"/ { gsub(/[",]/, "", $3); id=$3 }
        /"name"[[:space:]]*:[[:space:]]*"basic"/ { print id; exit }
      ')"
  if [[ -n "$SCOPE_ID" ]]; then
    kcadm get "client-scopes/${SCOPE_ID}/protocol-mappers/models" -r wattprint
  else
    echo "Scope 'basic' not found"
  fi
  echo "=== User profile: lastName ==="
  kcadm get users/profile -r wattprint
  exit 0
fi

if [[ -z "${ACCOUNT_ADMIN_CLIENT_SECRET:-}" ]]; then
  echo "ACCOUNT_ADMIN_CLIENT_SECRET is empty; set it in env or pass --write-env." >&2
  exit 1
fi

client_secret_json() {
  ACCOUNT_ADMIN_CLIENT_SECRET="$ACCOUNT_ADMIN_CLIENT_SECRET" "$PY_BIN" -c '
import json, os, sys
json.dump({"secret": os.environ["ACCOUNT_ADMIN_CLIENT_SECRET"]}, sys.stdout)
'
}

CLIENT_ID_UUID="$(kcadm get clients -r wattprint -q clientId=wattprint-account-admin --fields id \
  | tr -d '\r' \
  | awk -F'"' '/"id"/ { print $4; exit }')"

if [[ -z "$CLIENT_ID_UUID" ]]; then
  client_secret_json | kcadm create clients -r wattprint -f - \
    -s clientId=wattprint-account-admin \
    -s name="Wattprint account settings" \
    -s description="Service account of the account service: native account settings (profile, credentials, sessions, reset)." \
    -s enabled=true \
    -s publicClient=false \
    -s serviceAccountsEnabled=true \
    -s standardFlowEnabled=false \
    -s directAccessGrantsEnabled=false \
    -s implicitFlowEnabled=false \
    -s protocol=openid-connect >/dev/null
  echo "Created client wattprint-account-admin."
else
  client_secret_json | kcadm update "clients/${CLIENT_ID_UUID}" -r wattprint -f - \
    -s enabled=true \
    -s publicClient=false \
    -s serviceAccountsEnabled=true \
    -s standardFlowEnabled=false \
    -s directAccessGrantsEnabled=false \
    -s implicitFlowEnabled=false >/dev/null
  echo "Updated client wattprint-account-admin."
fi

kcadm add-roles -r wattprint \
  --uusername service-account-wattprint-account-admin \
  --cclientid realm-management \
  --rolename manage-users \
  --rolename view-users >/dev/null

echo "Assigned realm-management roles (manage-users, view-users) to service-account-wattprint-account-admin."

# Allow single-word names (PATCH /users/me sets lastName="" when there is no space):
# make lastName optional in the realm's User Profile (idempotent).
PROFILE_JSON="$(kcadm get users/profile -r wattprint)"
UPDATED_PROFILE="$(printf '%s' "$PROFILE_JSON" | "$PY_BIN" -c '
import json, sys
data = json.load(sys.stdin)
changed = False
for attr in data.get("attributes", []):
    if attr.get("name") == "lastName" and "required" in attr:
        attr.pop("required", None)
        changed = True
if changed:
    json.dump(data, sys.stdout)
')"
if [[ -n "$UPDATED_PROFILE" ]]; then
  printf '%s' "$UPDATED_PROFILE" | kcadm update users/profile -r wattprint -f - >/dev/null
  echo "Updated realm user profile: lastName is now optional."
else
  echo "Realm user profile: lastName is already optional."
fi

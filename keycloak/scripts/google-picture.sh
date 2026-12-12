#!/usr/bin/env bash
set -euo pipefail
export MSYS_NO_PATHCONV=1

# Adds the Google profile photo to a running realm without re-importing it (idempotent):
# the `picture` user-profile attribute and the `google-picture` identity provider mapper.
# Users get the photo at their next Google sign-in.
#
# Usage: KEYCLOAK_ADMIN_PASSWORD=... bash keycloak/scripts/google-picture.sh

KEYCLOAK_ADMIN_PASSWORD="${KEYCLOAK_ADMIN_PASSWORD:-demo-keycloak-admin-pw}"
PY_BIN="$(command -v python3 || command -v python)"

kcadm() {
  docker compose exec -T keycloak /opt/keycloak/bin/kcadm.sh "$@"
}

kcadm config credentials --server http://localhost:11095 --realm master --user admin \
  --password "$KEYCLOAK_ADMIN_PASSWORD" >/dev/null

# Only admins see or edit it, so it never shows on the sign-up form.
UPDATED_PROFILE="$(kcadm get users/profile -r wattprint | "$PY_BIN" -c '
import json, sys
data = json.load(sys.stdin)
if not any(a.get("name") == "picture" for a in data["attributes"]):
    data["attributes"].append({"name": "picture", "displayName": "Picture",
        "validations": {"length": {"max": 2048}},
        "permissions": {"view": ["admin"], "edit": ["admin"]}, "multivalued": False})
    json.dump(data, sys.stdout)
')"
if [[ -n "$UPDATED_PROFILE" ]]; then
  printf '%s' "$UPDATED_PROFILE" | kcadm update users/profile -r wattprint -f - >/dev/null
  echo "Added the picture attribute."
fi

if kcadm get identity-provider/instances/google/mappers -r wattprint | grep -q '"google-picture"'; then
  echo "Mapper google-picture is already there."
else
  kcadm create identity-provider/instances/google/mappers -r wattprint \
    -s name=google-picture -s identityProviderAlias=google \
    -s identityProviderMapper=google-user-attribute-mapper \
    -s 'config.syncMode=FORCE' -s 'config.jsonField=picture' -s 'config.userAttribute=picture' >/dev/null
  echo "Added mapper google-picture."
fi

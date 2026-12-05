#!/usr/bin/env bash
# Dumps every WattPrint database to ./backups/<UTC timestamp>/ and keeps the newest KEEP (default 14) sets.
# Run from the repo root on the host that runs compose, e.g. nightly from cron:
#   17 2 * * *  cd /srv/wattprint-fastapi && ./deploy/backup.sh
# Restore: docs/system/deploy.md, section "Khôi phục". A set is complete only when its folder has no .partial suffix.
set -euo pipefail
umask 077  # the dumps hold personal data and Keycloak password hashes
cd "$(dirname "$0")/.."
set -a; [ -f .env ] && . ./.env; set +a
keep=${KEEP:-14}
final=backups/$(date -u +%Y%m%dT%H%M%SZ)
dir=$final.partial
mkdir -p "$dir"
# service user database
for t in "db ${POSTGRES_USER:?} ${POSTGRES_DB:?}" "account-db account account" "copilot-db copilot copilot" \
         "notification-db notification notification" "text2sql-db text2sql text2sql" \
         "keycloak-db keycloak keycloak"; do
  set -- $t
  docker compose exec -T "$1" pg_dump -U "$2" -d "$3" -Fc > "$dir/$3.dump"
  echo "ok: $dir/$3.dump ($(wc -c < "$dir/$3.dump") bytes)"
done
mv "$dir" "$final"
ls -1d backups/*/ | grep -v '\.partial/$' | head -n -"$keep" | xargs -r rm -rf
rm -rf backups/*.partial  # an earlier run that died halfway

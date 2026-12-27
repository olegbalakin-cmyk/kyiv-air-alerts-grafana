#!/usr/bin/env bash
set -euo pipefail
umask 077
# Only public-key encryption; the decryption key is NEVER in Actions.
[[ -n "${BACKUP_DATABASE_URL:-}" && "${BACKUP_RECIPIENT:-}" =~ ^age1[0-9a-z]{58}$ ]] || { echo "Missing or invalid backup configuration"; exit 1; }
# Parse URL without logging it, enforce exact direct production endpoint and dedicated role.
python3 - <<'PY'
import os, urllib.parse
u=urllib.parse.urlsplit(os.environ["BACKUP_DATABASE_URL"])
assert u.scheme in ("postgresql","postgres"), "Invalid scheme"
assert u.hostname == "ep-still-violet-b5bg6mhp.c-7.us-east-2.aws.neon.tech", "Wrong endpoint"
assert u.username == "neon_backup_ro" and u.path == "/neondb", "Wrong role or database"
assert u.password and u.port in (None,5432), "Missing credentials or wrong port"
q=urllib.parse.parse_qs(u.query,strict_parsing=True)
assert q.get("sslmode") == ["verify-full"] and set(q)<= {"sslmode","channel_binding"}, "Require strict TLS"
PY
work=$(mktemp -d "${RUNNER_TEMP}/neon-backup-work.XXXXXX")
trap 'rm -rf "$work"' EXIT
out="${RUNNER_TEMP}/neon-backup-publish"
mkdir "$out"
export PGDATABASE="$BACKUP_DATABASE_URL"
export PGOPTIONS="-c default_transaction_read_only=on -c statement_timeout=180000 -c lock_timeout=5000"
export PGSSLROOTCERT=system
pg() { docker run --rm --user "$(id -u):$(id -g)" -e PGDATABASE -e PGOPTIONS -e PGSSLROOTCERT -v "$work:/backup" postgres:18 "$@"; }
# No connection URL on the command line or in logs.
check=$(pg psql -X -qAt -v ON_ERROR_STOP=1 -c "SELECT current_user='neon_backup_ro' AND current_database()='neondb' AND current_setting('server_version_num')::int BETWEEN 180000 AND 189999 AND NOT EXISTS (SELECT FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname <> 'information_schema' AND c.relkind IN ('r','p','m','S','f') AND (NOT has_schema_privilege(current_user,n.oid,'USAGE') OR NOT CASE WHEN c.relkind='S' THEN has_sequence_privilege(current_user,c.oid,'SELECT') ELSE has_table_privilege(current_user,c.oid,'SELECT') END OR c.relrowsecurity)) AND NOT EXISTS (SELECT FROM pg_roles WHERE rolname=current_user AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls OR rolreplication))" 2>"$work/check.log")
[[ "$check" == "t" ]] || { echo "Backup privilege preflight failed"; exit 1; }
# Use one database-level consistent snapshot. Preserve ACL/ownership definitions in archive.
if ! pg pg_dump --format=custom --compress=6 --lock-wait-timeout=5000 --file=/backup/database.dump 2>"$work/dump.log"; then
  echo "pg_dump failed (details suppressed to avoid leaking data)"; exit 1
fi
test -s "$work/database.dump"
pg pg_restore --list /backup/database.dump > "$work/toc"
# Decode every archive block before publishing, not only the table of contents.
pg pg_restore --file=/dev/null /backup/database.dump 2>"$work/restore-check.log"
for table in alert_episodes attack_events attack_event_sources attack_event_classifications ingestion_checkpoints; do
  grep -q "TABLE DATA public $table " "$work/toc" || { echo "Required table missing"; exit 1; }
done
# Encrypted bundle includes archive and checksum; no plaintext artifact.
(cd "$work"; sha256sum database.dump > SHA256SUMS; tar -cf bundle.tar database.dump SHA256SUMS toc)
age -r "$BACKUP_RECIPIENT" -o "$out/database.tar.age" "$work/bundle.tar"
(cd "$out"; sha256sum database.tar.age > SHA256SUMS)
test -s "$out/database.tar.age"
# Weekly copy is simply Sunday's daily dump retained longer: no duplicate Neon read.
days=7
if [[ "$(date -u +%u)" == 7 ]]; then days=35; fi
echo "retention_days=$days" >> "$GITHUB_OUTPUT"
echo "Encrypted backup ready; bytes=$(stat -c %s "$out/database.tar.age"); retention_days=$days"

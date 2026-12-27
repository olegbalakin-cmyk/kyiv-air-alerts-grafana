#!/usr/bin/env bash
set -euo pipefail
umask 077
work=$(mktemp -d)
container="neon-backup-test-$RANDOM-$$"
trap 'docker rm -f "$container" >/dev/null 2>&1 || true; rm -rf "$work"' EXIT
docker run -d --name "$container" -e POSTGRES_HOST_AUTH_METHOD=trust postgres:18 >/dev/null
for n in $(seq 1 60); do
  if docker exec "$container" pg_isready -U postgres >/dev/null 2>&1; then break; fi
  sleep 1
done
docker exec "$container" pg_isready -U postgres
docker exec "$container" psql -U postgres -v ON_ERROR_STOP=1 -c 'CREATE TABLE fixture(id integer PRIMARY KEY, payload text NOT NULL); INSERT INTO fixture VALUES (1, $$test$$), (2, $$recovery$$);'
docker exec "$container" createdb -U postgres restored
docker exec "$container" pg_dump -U postgres -Fc postgres > "$work/database.dump"
age-keygen -o "$work/key" 2>/dev/null
recipient=$(age-keygen -y "$work/key")
(cd "$work"; sha256sum database.dump > SHA256SUMS; tar -cf bundle.tar database.dump SHA256SUMS)
age -r "$recipient" -o "$work/database.tar.age" "$work/bundle.tar"
mkdir "$work/unpacked"
age -d -i "$work/key" "$work/database.tar.age" | tar -xf - -C "$work/unpacked"
(cd "$work/unpacked"; sha256sum -c SHA256SUMS)
docker exec -i "$container" pg_restore -U postgres --exit-on-error --no-owner --no-acl -d restored < "$work/unpacked/database.dump"
[[ "$(docker exec "$container" psql -U postgres -d restored -Atc 'SELECT count(*) FROM fixture')" == 2 ]]
[[ "$(docker exec "$container" psql -U postgres -d restored -Atc 'SELECT payload FROM fixture WHERE id=2')" == recovery ]]
cp "$work/database.tar.age" "$work/damaged.age"
truncate -s -1 "$work/damaged.age"
if age -d -i "$work/key" "$work/damaged.age" >/dev/null 2>&1; then echo "Tampered ciphertext accepted"; exit 1; fi
bash -n ops/neon-backup/backup.sh
echo "OFFLINE_BACKUP_RESTORE_PASS"

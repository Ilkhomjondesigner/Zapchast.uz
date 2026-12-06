#!/bin/sh
# Kunlik zaxira: cron -> 0 3 * * * /opt/zapchast/deploy/backup.sh
set -e
D=/opt/zapchast/data; B=/opt/zapchast/backups; mkdir -p "$B"
sqlite3 "$D/zapchast.db" ".backup '$B/db-$(date +%F).sqlite'"
tar -czf "$B/uploads-$(date +%F).tgz" -C "$D" uploads
find "$B" -type f -mtime +14 -delete

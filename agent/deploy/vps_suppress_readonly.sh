#!/usr/bin/env bash
# Server par chalta hai: SIRF PADHTA HAI. Do-not-contact (STOP) list ka haal.
DB=/home/sales.ivinfotech.com/aisales/backend/sales_system.db
sqlite3 "file:$DB?mode=ro" ".tables" | tr -s ' ' '\n' | grep -i -E "suppress|dnc|optout|opt_out|unsub"
for t in $(sqlite3 "file:$DB?mode=ro" ".tables" | tr -s ' ' '\n' | grep -i -E "suppress|dnc|optout|opt_out"); do
  echo "== $t"; sqlite3 -header "file:$DB?mode=ro" "pragma table_info($t);" | cut -d'|' -f2 | tr '\n' ' '; echo
  sqlite3 -separator '|' "file:$DB?mode=ro" "select * from $t;" | sed -E 's/([0-9]{2})[0-9]{6}([0-9]{4})/\1******\2/g' | head -60
done

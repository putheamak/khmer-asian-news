# reads only: why Ask failed (reason, never the question), Wikidata on Cambodian places, OpenStreetMap search
UA="TapromAsk/1.0 (https://taprom.com)"
(cd server && ID=$(npx --yes wrangler d1 list --json 2>/dev/null | jq -r '.[]|select(.name=="khmerasian").uuid') && sed -i "s/DATABASE_ID/$ID/" wrangler.toml && npx --yes wrangler d1 execute "$(grep -m1 database_name wrangler.toml | cut -d'"' -f2)" --remote --json --command "SELECT strftime('%m-%d %H:%M', created+25200, 'unixepoch') AS h, sources FROM ask_log WHERE sources LIKE '[\"error\"%' AND created > CAST(strftime('%s','now') AS INTEGER)-90000 ORDER BY id" | jq -r '.[0].results[]|"PROBE error \(.h) \(.sources)"')
# failures of the question about commune offices, on the free key: raw answer of the light model

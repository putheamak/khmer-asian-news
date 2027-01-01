#!/bin/bash
# The local post server for the browser checks and server tests (fake Telegram token and fake Gemini, nothing real).
# Start: bash tools/local/start_server.sh     Stop: bash tools/local/start_server.sh stop   (always stop before committing)
cd "$(dirname "$0")/../../server" || exit 1; export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1
if [ "$1" = stop ]; then pkill -f "wrangler dev"; pkill -f fakegem.py; rm -f .dev.vars; exit 0; fi
[ -d /tmp/lf/node_modules/leaflet ] || (mkdir -p /tmp/lf && cd /tmp/lf && npm i leaflet@1.9.4 >/dev/null 2>&1)      # map pictures for check_deals / check_invoice
printf 'TELEGRAM_BOT_TOKEN=123456:TESTTOKEN\nEDITOR_TG_IDS=1001\nGEMINI_API_KEY=fake\nGEMINI_BASE=http://127.0.0.1:8790\nASK_SITE=http://127.0.0.1:8790/\nKIT_SITE=http://127.0.0.1:8790/\nWIKI_BASE=http://127.0.0.1:8790/\nOPENALEX_BASE=http://127.0.0.1:8790/oa/\nOSM_BASE=http://127.0.0.1:8790/osm/\nTAVILY_API_KEY=fake\nTAVILY_BASE=http://127.0.0.1:8790\nLINK_LOCAL=1\nTG_BASE=http://127.0.0.1:8790\nGH_DISPATCH_TOKEN=localtest\nGH_REPO=local/test\n' > .dev.vars
npx wrangler d1 execute khmerasian --local --file=schema.sql 2>&1 | grep -iE "error" | head -3
(python3 ../tools/local/fakegem.py > /tmp/fg.log 2>&1 &); (nohup npx wrangler dev --local --port 8787 > /tmp/wr.log 2>&1 &)
for i in $(seq 40); do sleep 2; curl -s localhost:8787/api/health && break; done; echo

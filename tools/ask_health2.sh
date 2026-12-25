#!/usr/bin/env bash
# read-only: what outside addresses answered our live server (Gemini, Wikipedia), and from which Cloudflare city it called
set -u; G=https://api.cloudflare.com/client/v4/graphql; H=(-H "Authorization: Bearer $CLOUDFLARE_API_TOKEN" -H "Content-Type: application/json")
q() { jq -n --arg q "$1" '{query:$q}' | curl -s $G "${H[@]}" --data @-; }
q '{__type(name:"AccountWorkersSubrequestsAdaptiveGroupsDimensions"){fields{name}}}' | jq -r '"HEALTH dims "+([.data.__type.fields[]?.name]|join(" "))'
for D in 2026-12-23 2026-12-25; do
q "{viewer{accounts(filter:{accountTag:\"$CLOUDFLARE_ACCOUNT_ID\"}){workersSubrequestsAdaptiveGroups(limit:200,filter:{scriptName:\"khmerasian-api\",datetime_geq:\"${D}T06:00:00Z\",datetime_leq:\"${D}T17:00:00Z\",hostname:\"generativelanguage.googleapis.com\"}){sum{subrequests} dimensions{hostname httpResponseStatus coloCode datetimeHour}}}}}" | jq -r --arg d $D 'if .errors then "HEALTH sub "+(.errors[0].message) else .data.viewer.accounts[0].workersSubrequestsAdaptiveGroups[]|"HEALTH sub \($d) \(.dimensions.datetimeHour) Gemini answered \(.dimensions.httpResponseStatus) from \(.dimensions.coloCode) x\(.sum.subrequests)" end' | head -40
q "{viewer{accounts(filter:{accountTag:\"$CLOUDFLARE_ACCOUNT_ID\"}){workersInvocationsAdaptive(limit:100,filter:{scriptName:\"khmerasian-api\",datetime_geq:\"${D}T06:00:00Z\",datetime_leq:\"${D}T17:00:00Z\"}){dimensions{coloCode}sum{requests}}}}}" | jq -r --arg d $D 'if .errors then "HEALTH colo "+(.errors[0].message) else .data.viewer.accounts[0].workersInvocationsAdaptive[]|"HEALTH colo \($d) \(.dimensions.coloCode) \(.sum.requests)" end'
done
cd server && npx --yes wrangler d1 info khmerasian --json 2>/dev/null | jq -r "\"HEALTH db region: \(.running_in_region) \(.region // \"\")\""

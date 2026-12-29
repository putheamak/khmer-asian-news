# usage: run.sh workflow.yml → dispatches, waits, prints the run id
R=putheamak/khmer-asian-news; W=$1; shift
gh api -X POST repos/$R/actions/workflows/$W/dispatches -f ref=${REF:-main} "$@" || exit 1
sleep 8
id=$(gh api "repos/$R/actions/workflows/$W/runs?per_page=1" --jq '.workflow_runs[0].id')
while [ "$(gh api repos/$R/actions/runs/$id --jq .status)" != completed ]; do sleep 6; done
echo $id $(gh api repos/$R/actions/runs/$id --jq .conclusion)

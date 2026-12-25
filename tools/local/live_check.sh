#!/bin/bash
# Waits until the last pushed commit is published, then prints the live site's answers (workflow "Domain check").
# bash tools/local/live_check.sh            → deploys + Domain check
# bash tools/local/live_check.sh open       → real browser on the live site ("Facebook box probe"; also: phsar-live, linkedin, linkedin-live, word, plugin, latest)
P=repos/putheamak/khmer-asian-news; W=domain-check.yml; A=(-f ref=main); [ -n "$1" ] && W=fb-probe.yml && A+=(-f "inputs[video]=$1")
H=$(git rev-parse origin/main)
for i in $(seq 40); do o=$(gh api "$P/actions/runs?head_sha=$H&per_page=20" -q '.workflow_runs[]|[.name,.status,.conclusion]|@tsv'); [ -n "$o" ] && ! echo "$o" | grep -qE "in_progress|queued|waiting|pending" && break; sleep 8; done; echo "$o"
T=$(date -u +%Y-%m-%dT%H:%M:%SZ); gh api -X POST $P/actions/workflows/$W/dispatches "${A[@]}"
for i in $(seq 70); do sleep 6; r=$(gh api "$P/actions/workflows/$W/runs?event=workflow_dispatch&per_page=1" -q ".workflow_runs[0]|select(.created_at>=\"$T\")|[.id,.status,.conclusion]|@tsv"); case "$r" in *completed*) break;; esac; done; echo "$r"
gh run view $(echo $r|cut -d' ' -f1) -R putheamak/khmer-asian-news --log | sed -E 's/^[^Z]*Z //' > /tmp/run.txt; grep -E "^(BUILD|STEADY|MODDEALS|INVOICE|OPEN|INSTALL|RESULT|DEALS)" /tmp/run.txt | cut -c1-250; echo "(whole log: /tmp/run.txt)"

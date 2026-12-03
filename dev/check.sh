#!/usr/bin/env bash
# Checks the skill against the Agent Skills spec and the universal rules (no Sematext or agent specifics).
set -u
cd "$(dirname "$0")/.."
fail=0
err() { echo "FAIL: $*"; fail=1; }

[ -f SKILL.md ] || { echo "FAIL: SKILL.md missing"; exit 1; }
fm=$(awk 'NR==1 && $0!="---"{exit} NR>1 && $0=="---"{exit} NR>1{print}' SKILL.md)
name=$(printf '%s\n' "$fm" | sed -n 's/^name: *//p')
desc=$(printf '%s\n' "$fm" | sed -n 's/^description: *//p')
[ "$name" = "$(basename "$PWD")" ] || err "name '$name' does not match folder '$(basename "$PWD")'"
[ -n "$desc" ] || err "description missing"
[ "${#desc}" -le 1024 ] || err "description is ${#desc} chars (max 1024)"
[ "$(wc -l < SKILL.md)" -le 500 ] || err "SKILL.md is longer than 500 lines"

# Every references/, assets/ or scripts/ path the skill mentions must exist.
for p in $(grep -rhoE '(references|assets|scripts)/[A-Za-z0-9_./-]+' SKILL.md references assets scripts 2>/dev/null | sed 's/[.,)]*$//' | sort -u); do
  [ -e "$p" ] || err "missing file: $p"
done

files=$(find SKILL.md README.md references assets scripts -type f -not -path '*/__pycache__/*' 2>/dev/null)
grep -n $'\xe2\x80\x94' $files; rc=$?
[ "$rc" -eq 0 ] && err "em-dash found"
[ "$rc" -gt 1 ] && err "em-dash check could not run (grep exit $rc)"
grep -nE 'SC-[0-9]{4,}|sematext-cloud|Haris|hsa_|US\.k8s|sematext-ops|\b(22315|75757|23327|25495|26238|60879)\b' $files && err "Sematext-internal reference found"
grep -nE 'subagent_type|SendMessage|superpowers:|effort: *xhigh|\.claude/agents' $files && err "agent-specific mechanic found"

python3 dev/census_test.py >/dev/null 2>&1 || err "census tests fail (python3 dev/census_test.py)"

[ "$fail" -eq 0 ] && echo "OK"
exit "$fail"

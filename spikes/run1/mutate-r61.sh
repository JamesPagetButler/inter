#!/usr/bin/env bash
# Mutation run for packet #61 (r61: the system-file route G1, the S4 layout G2).
# Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label r61-s1 --timeout 600 -- bash spikes/run1/mutate-r61.sh ID
# Each mutant: copy the WHOLE spikes/run1 tree to a temp dir, replace the single line marked
# `# <ID>-anchor` in one copied file (indentation kept), check the anchor matched exactly once and
# the copy changed, then run the COPIED r61 test files. The originals are never edited; their
# shas are verified at the end. A mutant is KILLED when the copied tests fail.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_sysfile.py)
TESTS+=(test_r1.2a_sysfile_run.py)
[ -f "$D/test_r1.2a_s4layout.py" ] && TESTS+=(test_r1.2a_s4layout.py)
orig_shas() { sha256sum "$D"/*.py "$D"/*.sh; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# ID | file | replacement line | name
MUTANTS=(
  "S1|r1.2a_sysfile.py|if False:|two-texts-one-path-accepted"
  "S2|r1.2a_sysfile.py|if False:|mode-wider-than-600-accepted"
  "S4|r1.2a_sysfile.py|fd = os.open(path, os.O_WRONLY + os.O_CREAT + os.O_TRUNC, FILE_MODE)|overwrite-accepted"
  "S5|r1.2a_sysfile.py|if False:|file-differs-from-pinned-assembly"
  "S6|r1.2a_sysfile.py|path = check_run_dir(run_dir) / \"system.txt\"|one-path-for-every-text"
  "S7|r1.2a_sysfile.py|argv[i + 1] = str(path)|path-passed-as-string-prompt"
  "S8|r1.2a_sysfile.py|})|system-file-sha-not-logged"
  "S9|r1.2a_sysfile.py|if False:|run-dir-inside-repo"
  "S10|r1.2a_runners.py|if False:|string-route-over-131072"
)
[ -f "$D/r1.2a_s4layout.py" ] && [ -f "$D/mutants-r61-g2.txt" ] && mapfile -t -O "${#MUTANTS[@]}" MUTANTS < "$D/mutants-r61-g2.txt"

id=${1:?usage: mutate-r61.sh ID}
row=""
for m in "${MUTANTS[@]}"; do [ "${m%%|*}" = "$id" ] && row=$m; done
[ -n "$row" ] || { echo "unknown mutant $id"; exit 2; }
IFS='|' read -r _ file repl name <<<"$row"
cp -r "$D" "$TMP/run1" || exit 2
rm -rf "$TMP/run1/__pycache__"
f="$TMP/run1/$file"
n=$(grep -c "# $id-anchor\$" "$f")
[ "$n" -eq 1 ] || { echo "$id: anchor count $n (want 1)"; exit 2; }
before=$(sha256sum < "$f")
python3 - "$f" "$id" "$repl" <<'PY' || exit 2
import re, sys
f, mid, repl = sys.argv[1:4]
src = open(f, encoding="utf-8").read().split("\n")
for i, ln in enumerate(src):
    if re.search(rf"# {re.escape(mid)}-anchor$", ln):
        src[i] = ln[:len(ln) - len(ln.lstrip())] + repl
open(f, "w", encoding="utf-8").write("\n".join(src))
PY
[ "$before" != "$(sha256sum < "$f")" ] || { echo "$id: copy unchanged"; exit 2; }
args=(); for t in "${TESTS[@]}"; do args+=("$TMP/run1/$t"); done
L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider \
  --import-mode=importlib "${args[@]}" > "$TMP/out.txt" 2>&1
trc=$?
nf=$(grep -cE '^FAILED|^ERROR' "$TMP/out.txt")
[ "$BEFORE" = "$(orig_shas)" ] || { echo "originals CHANGED"; exit 3; }
echo "originals unchanged: yes"
if [ "$trc" -ne 0 ]; then echo "$id $name: KILLED (pytest exit $trc; $nf failing: $(grep -oE '^FAILED [^ ]+' "$TMP/out.txt" | head -3 | tr '\n' ' '))"
else echo "$id $name: SURVIVED"; fi

#!/usr/bin/env bash
# Mutation run for packet #61 (r61: the system-file route G1, the S4 layout G2), made valid by
# packet #63 G3. Run ONLY under boxrun, ONE mutant per boxrun call:
#   boxrun --wait --priority P3 --label r63-s1 --timeout 600 -- bash spikes/run1/mutate-r61.sh ID
# ID BASE runs the UNMUTATED copy: it must pass, else the batch halts (exit 4).
# Each mutant: copy spikes/run1 to TMP/repo/spikes/run1 (the repo layout is mirrored, so the copy's
# REPO = HERE.parents[1] is TMP/repo, not /tmp, and pytest's tmp_path is outside it: the earlier
# copy at TMP/run1 made REPO=/tmp and the S9 guard refused every tmp_path), replace the single
# line marked `# <ID>-anchor` (indentation kept), check the anchor matched once and the copy
# changed, then run the COPIED r61 tests with L3_REPO = the real repo (for git cat-file).
# Killed rule (cartan 1794): KILLED only if the mutant's OWN test (5th field) is among the failing.
set -u
cd "$(dirname "$0")/../.." || exit 1
D=spikes/run1
TESTS=(test_r1.2a_sysfile.py test_r1.2a_sysfile_run.py test_r1.2a_s4layout.py)
orig_shas() { sha256sum "$D"/*.py "$D"/*.sh; }
BEFORE=$(orig_shas)
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
SF=test_r1.2a_sysfile.py
SR=test_r1.2a_sysfile_run.py

# ID | file | replacement line | name | own test.  S1's own test was CHANGED AFTER its first result,
# by director ruling (contextus-impl seq 1803): S1 disables the "exists with different bytes" guard,
# which test_existing_path_with_different_bytes_refused exercises; test_two_texts_get_two_files_...
# checks a different property (distinct texts, distinct files) and passes by design. Cartan may overrule.
MUTANTS=(
  "S1|r1.2a_sysfile.py|if False:|two-texts-one-path-accepted|$SF::test_existing_path_with_different_bytes_refused"
  "S2|r1.2a_sysfile.py|if False:|mode-wider-than-600-accepted|$SF::test_mode_wider_than_600_refused"
  "S4|r1.2a_sysfile.py|fd = os.open(path, os.O_WRONLY + os.O_CREAT + os.O_TRUNC, FILE_MODE)|overwrite-accepted|$SF::test_write_once_never_overwrites"
  "S5|r1.2a_sysfile.py|if False:|file-differs-from-pinned-assembly|$SF::test_file_differing_from_pinned_assembly_refused"
  "S6|r1.2a_sysfile.py|path = check_run_dir(run_dir) / \"system.txt\"|one-path-for-every-text|$SF::test_two_texts_get_two_files_each_its_own_bytes"
  "S7|r1.2a_sysfile.py|argv[i + 1] = str(path)|path-passed-as-string-prompt|$SF::test_argv_file_route_other_flags_unchanged"
  "S8|r1.2a_sysfile.py|})|system-file-sha-not-logged|$SR::test_runner_passes_file_and_logs_both_shas"
  "S9|r1.2a_sysfile.py|if False:|run-dir-inside-repo|$SF::test_run_dir_inside_repo_refused"
  "S10|r1.2a_runners.py|if False:|string-route-over-131072|$SR::test_string_route_refuses_over_131072_bytes"
)
mapfile -t -O "${#MUTANTS[@]}" MUTANTS < "$D/mutants-r61-g2.txt"
[ -f "$D/mutants-r63-g4.txt" ] && mapfile -t -O "${#MUTANTS[@]}" MUTANTS < "$D/mutants-r63-g4.txt"
[ -f "$D/tests-r63-g4.txt" ] && mapfile -t -O "${#TESTS[@]}" TESTS < "$D/tests-r63-g4.txt"

# packet #71 (cartan 1863): REFUSE TO START if any row's own-test file is not in the run set (TESTS
# plus tests-r63-g4.txt); a row outside it can never fail, which is what hid F8.
bad=""; for m in "${MUTANTS[@]}"; do IFS='|' read -r mi _ _ _ mo <<<"$m"; mf=${mo%%::*}; hit=0
  for t in "${TESTS[@]}"; do [ "$t" = "$mf" ] && hit=1; done; [ "$hit" -eq 1 ] || bad+=" $mi:$mf"; done
[ -z "$bad" ] || { echo "REFUSED: own-test file not in the run set (row:file):$bad"; exit 5; }  # H1-anchor
id=${1:?usage: mutate-r61.sh ID|BASE}
W="$TMP/repo/$D"
mkdir -p "$W" && cp -r "$D/." "$W/" || exit 2
rm -rf "$W/__pycache__"
if [ "$id" != BASE ]; then
  row=""
  for m in "${MUTANTS[@]}"; do [ "${m%%|*}" = "$id" ] && row=$m; done
  [ -n "$row" ] || { echo "unknown mutant $id"; exit 2; }
  IFS='|' read -r _ file repl name own <<<"$row"
  f="$W/$file"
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
fi
args=(); for t in "${TESTS[@]}"; do args+=("$W/$t"); done
L3_REPO="$PWD" PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -rfE --tb=no -p no:cacheprovider \
  --import-mode=importlib "${args[@]}" > "$TMP/out.txt" 2>&1
trc=$?
failing=$(grep -oE '^(FAILED|ERROR) [^ ]+' "$TMP/out.txt" | sed -E 's|^[A-Z]+ ||; s|.*/||' | sort -u)
summary=$(grep -E '[0-9]+ (passed|failed)' "$TMP/out.txt" | tail -1)
[ "$BEFORE" = "$(orig_shas)" ] || { echo "originals CHANGED"; exit 3; }
echo "originals unchanged: yes"
if [ "$id" = BASE ]; then
  if [ "$trc" -eq 0 ]; then echo "BASELINE: PASS ($summary)"; exit 0; fi
  echo "BASELINE: FAIL (pytest exit $trc; $summary)"; printf '  failing %s\n' $failing; exit 4
fi
nf=$(printf '%s\n' "$failing" | grep -c .)
printf '  failing %s\n' $failing
if [ "$trc" -ne 0 ] && printf '%s\n' "$failing" | grep -qxF "$own"; then
  echo "$id $name: KILLED (own test ${own#*::} fails; $nf failing in all)"
elif [ "$trc" -ne 0 ]; then echo "$id $name: NOT KILLED (own test ${own#*::} passes; $nf unrelated failing)"
else echo "$id $name: SURVIVED"; fi

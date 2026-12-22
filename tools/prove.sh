#!/bin/bash
# tools/prove.sh PKG [STATUS | norun]: the proving build of //PKG:PKG and of the crates it rests on,
# from a clean Bazel state, then three runs of the executable it made. With `norun` in place of a
# status it does not run the executable, and its verdict says so: for a program whose run takes
# minutes or more, which is then run and timed by itself (tools/run-once.sh). Its last line is its
# verdict: "RESULT: PASS ..." (and it exits with 0) only if every check below held. From the repo root:
#   tools/prove.sh small 1          the 4×4 board, whose answer is a draw
#   tools/prove.sh t7full norun     the 7×6 board; then run the program it made
#
# It stops, with "RESULT: FAIL" and exit status 1, when:
#   - `bazel clean` fails, or leaves an executable behind;
#   - `bazel build` fails, or the pipe that copies its output does;
#   - the executable is missing, or differs from its `.verdict`;
#   - anything allows, mentions, lists or declares an axiom (the baseline is none);
#   - a run ends in a signal, or with an exit status that is not 0, 1 or 2;
#   - a run's exit status is not STATUS, when one is given (give it when reproducing a result).
#   - the spec's sha256 is not the one in spec/rules.sha256, or the tree has
#     uncommitted changes (either is allowed only with `--dev` as the first argument, for work in
#     progress; the output then says DEV and its RESULT line is no result to quote).
# There is no `set -e`: an exit status of 1 or 2 from the program is a valid answer, not a failure.
set -u -o pipefail
dev=0; devtag=""
if [ "${1:-}" = --dev ]; then dev=1; shift; fi
pkg=${1:?usage: tools/prove.sh [--dev] PKG [STATUS | norun]}
claimed=${2:-}
fail() { echo; echo "RESULT: FAIL: $*"; exit 1; }
frozen=$(grep -o '[0-9a-f]\{64\}' spec/rules.sha256 | head -1)
[ -n "$frozen" ] || fail "no digest found in spec/rules.sha256"
spec_now=$(sha256sum spec/specs/Lib.antt | cut -d' ' -f1)
dirty=$(git status --porcelain --untracked-files=no | wc -l)
if [ "$dev" = 1 ]; then
  devtag=" (DEV: not enforced, no result to quote)"
  echo "DEV RUN: the spec digest and the clean tree are not enforced; this is no result to quote"
else
  [ "$spec_now" = "$frozen" ] || fail "spec/specs/Lib.antt has sha256 $spec_now, and the frozen one is $frozen (use --dev for work in progress)"
  [ "$dirty" = 0 ] || fail "the tree has $dirty uncommitted change(s) (commit them, or use --dev for work in progress)"
fi

# The crates it rests on: every //FOLDER:NAME that its BUILD.bazel names, and those that they name.
crates="$pkg"
targets="//$pkg:$pkg"
todo="$pkg"
while [ -n "$todo" ]; do
  next=""
  for crate in $todo; do
    for label in $(grep -o '"//[a-z_0-9]*:[a-z_0-9]*"' "$crate/BUILD.bazel" | tr -d '"' | grep -v '^//visibility:'); do
      folder=${label#//}; folder=${folder%%:*}
      case " $crates " in *" $folder "*) ;; *) crates="$crates $folder"; targets="$targets $label"; next="$next $folder" ;; esac
    done
  done
  todo=$next
done
case " $crates " in *" spec "*) ;; *) fail "$pkg does not rest on the rules in //spec" ;; esac
binary="bazel-bin/$pkg/$pkg"

echo "## When and where"
date -Is
echo "commit $(git rev-parse HEAD)"
echo "uncommitted changes in $(echo $crates | sed 's/ /\/, /g')/ and the module files: $(git status --porcelain -- $crates MODULE.bazel MODULE.bazel.lock .bazelrc .bazelversion | wc -l)"
echo "sha256 of spec/specs/Lib.antt: $spec_now (frozen: $frozen)"
echo "uncommitted changes in the whole tree: $dirty"
echo "Rattle checkout: commit $(git -C ../rattle rev-parse HEAD)"
bazel --version
lscpu | grep -E '^(Model name|CPU\(s\)|Thread\(s\) per core|Core\(s\) per socket):'
grep MemTotal /proc/meminfo
uname -sr
grep PRETTY_NAME /etc/os-release
echo "cores this job may use: $(taskset -cp $$ | sed 's/.*: //')"

echo
echo "## bazel clean"
bazel clean 2>&1 || fail "bazel clean ended with status $?"
[ -e "$binary" ] && fail "$binary is still there after bazel clean"

echo
echo "## bazel build $targets"
start=$(date +%s)
log=$(mktemp)
bazel build $targets 2>&1 | tee "$log"
ends=("${PIPESTATUS[@]}")
echo "bazel exit status ${ends[0]}"
echo "build wall time $(( $(date +%s) - start )) s"
[ "${ends[0]}" = 0 ] || { rm -f "$log"; fail "bazel build ended with status ${ends[0]}"; }
[ "${ends[1]}" = 0 ] || { rm -f "$log"; fail "copying the build's output ended with status ${ends[1]}"; }

echo
echo "## What it made"
[ -x "$binary" ] || { rm -f "$log"; fail "$binary is missing or not executable"; }
[ -e "$binary.verdict" ] || { rm -f "$log"; fail "$binary.verdict is missing"; }
stat -L -c '%s bytes  %n' "$binary" "$binary.verdict"
sha256sum "$binary" "$binary.verdict"
cmp -s "$binary" "$binary.verdict" || { rm -f "$log"; fail "$binary differs from its .verdict"; }
echo "$binary and its .verdict are the same bytes"

echo
echo "## Axioms (the baseline is none)"
builds=""; found=""
for crate in $crates; do builds="$builds $crate/BUILD.bazel"; found="$found bazel-bin/$crate"; done
allowed=$(cat $builds | grep -c 'axioms')
mentioned=$(grep -c -i axiom "$log")
rm -f "$log"
listed=$(find -L $found -maxdepth 1 -name '*.verdict.axioms' | wc -l)
declared=$(grep -r -E '^\s*(pub\s+)?(axiom|postulate)\b' $crates --include=*.antt --include=*.rt | wc -l)
echo "Lines of$builds that mention axioms: $allowed (a rule has to list each axiom that it allows)"
echo "Lines of the build output above that mention an axiom: $mentioned"
echo "Files named *.verdict.axioms under$found: $listed"
echo "Lines of the sources that declare an axiom: $declared"
[ "$allowed" = 0 ] && [ "$mentioned" = 0 ] && [ "$listed" = 0 ] && [ "$declared" = 0 ] || fail "the axiom baseline is none, and one of the four counts above is not 0"

if [ "$claimed" = norun ]; then
  date -Is
  echo
  echo "RESULT: PASS (NOT RUN)$devtag: the proving build of $targets passed from a clean state with no axiom. Its executable was not run here, so this says nothing yet about its exit status"
  exit 0
fi

echo
echo "## Three runs"
answer=""
for i in 1 2 3; do
  # Python reports how the child ended: a status of its own, or a signal that killed it.
  end=$(python3 -c '
import subprocess, sys, time
start = time.monotonic()
code = subprocess.run([sys.argv[1]]).returncode
ms = round((time.monotonic() - start) * 1000)
print(f"signal {-code} {ms}" if code < 0 else f"status {code} {ms}")' "$binary") || fail "run $i could not be started"
  set -- $end
  [ "$1" = status ] || fail "run $i was killed by signal $2 after $3 ms: that is no answer"
  echo "run $i: exited by itself with status $2 after $3 ms"
  case $2 in 0|1|2) ;; *) fail "run $i's exit status $2 is not 0, 1 or 2" ;; esac
  [ -z "$claimed" ] || [ "$2" = "$claimed" ] || fail "run $i's exit status is $2, and the claimed one is $claimed"
  [ -z "$answer" ] || [ "$2" = "$answer" ] || fail "run $i's exit status is $2, and an earlier run's was $answer"
  answer=$2
done
date -Is
echo
echo "RESULT: PASS$devtag: the proving build of $targets passed from a clean state with no axiom, and its executable exited by itself with status $answer in each of three runs${claimed:+ (the claimed status)}"

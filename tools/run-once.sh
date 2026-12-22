#!/bin/bash
# tools/run-once.sh BINARY [STATUS [SHA256]]: one run of a proved executable, and how it ended. It prints
# the executable's sha256 (compare it with the proving build's record), whether the run exited by
# itself or was killed by a signal, its exit status and its wall time. Its last line is
# "RESULT: PASS ..." (and it exits with 0) only if the run exited by itself with a status of 0, 1
# or 2, and with STATUS if one is given. With SHA256 it also fails, before running anything, unless
# the file it runs has that digest: it hashes the very file it then executes (one open file, run
# through /proc/self/fd), not a path that could be swapped in between. A signal is no answer: a Rattle program that runs out of
# stack or of heap dies of one. From the repo root, after tools/prove.sh t7full norun:
#   tools/run-once.sh bazel-bin/t7full/t7full 2
set -u
bin=${1:?usage: tools/run-once.sh BINARY [STATUS]}
claimed=${2:-}
want_sha=${3:-}
fail() { echo; echo "RESULT: FAIL: $*"; exit 1; }
[ -x "$bin" ] || fail "$bin is missing or not executable"
date -Is
echo "commit $(git rev-parse HEAD)"
# One open file for both the hash and the run: the child runs the descriptor that was hashed.
exec 9< "$bin" || fail "$bin cannot be opened"
sha=$(sha256sum <&9 | cut -d' ' -f1)
echo "$sha  $bin"
if [ -n "$want_sha" ] && [ "$sha" != "$want_sha" ]; then fail "the sha256 of $bin is $sha, and the expected one is $want_sha"; fi
[ -e "$bin.verdict" ] && { cmp -s "$bin" "$bin.verdict" && echo "$bin and its .verdict are the same bytes" || fail "$bin differs from its .verdict"; }
echo "cores this run may use: $(taskset -cp $$ | sed 's/.*: //'); load average $(cut -d' ' -f1-3 /proc/loadavg)"
end=$(python3 -c '
import resource, subprocess, sys, time
start = time.monotonic()
code = subprocess.run([sys.argv[1]], pass_fds=(9,)).returncode
seconds = time.monotonic() - start
use = resource.getrusage(resource.RUSAGE_CHILDREN)
kind = "signal %d" % -code if code < 0 else "status %d" % code
print("%s %.1f %.1f %.1f %d" % (kind, seconds, use.ru_utime, use.ru_stime, use.ru_maxrss))' "/proc/self/fd/9") || fail "the run could not be started"
set -- $end
echo "wall time $3 s, user $4 s, system $5 s, largest resident size $6 KiB"
echo "load average after the run: $(cut -d' ' -f1-3 /proc/loadavg)"
date -Is
[ "$1" = status ] || fail "the run was killed by signal $2 after $3 s: that is no answer"
echo "the run exited by itself with status $2"
case $2 in 0|1|2) ;; *) fail "the exit status $2 is not 0, 1 or 2" ;; esac
[ -z "$claimed" ] || [ "$2" = "$claimed" ] || fail "the exit status is $2, and the claimed one is $claimed"
echo
echo "RESULT: PASS: $bin exited by itself with status $2 after $3 s${claimed:+ (the claimed status)}"

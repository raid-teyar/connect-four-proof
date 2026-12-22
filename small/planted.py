#!/usr/bin/env python3
"""Plants one bug at a time in the 4×4 program, its contract or a lemma, and asks the proof checker.

Each bug is one text replacement. For each: apply it, run `bazel run //small:small.dev`,
print whether the checker refused it and the goals it named, and put the file back (in the copy).
A bug that the checker accepts would mean the contract says less than it seems to.
It works on a copy of the project under out/ and never changes the checkout. Run from the repo root: python3 small/planted.py [WORD], where WORD limits it to the bugs with that word in their name
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import planted_copy
planted_copy.enter("small")  # a disposable copy under out/: only the copy is changed

HERE = os.getcwd()  # printed as "." so that the output names no folder of the machine it ran on

BUGS = [
    ("code: the fourth line of four_at reads one cell twice",
     "small/src/main.rt",
     "let falling = holds(cells, player, c + 3, r) & holds(cells, player, c + 2, r + 1)",
     "let falling = holds(cells, player, c + 2, r) & holds(cells, player, c + 2, r + 1)"),
    ("code: has_four skips the last column",
     "small/src/main.rt",
     "    while c < 4 {\n        found = four_in_column(cells, player, c) | found;",
     "    while c < 3 {\n        found = four_in_column(cells, player, c) | found;"),
    ("code: height skips the top row",
     "small/src/main.rt",
     "    while r < 4 {\n        if cells[c * 4 + r] != 0 {",
     "    while r < 3 {\n        if cells[c * 4 + r] != 0 {"),
    ("code: solve tests the player to move for four in a row, not the one who moved",
     "small/src/main.rt",
     "    if has_four(cells, other) {",
     "    if has_four(cells, player) {"),
    ("code: solve calls a full board a loss",
     "small/src/main.rt",
     "    if empty == 0 {\n        return 1;",
     "    if empty == 0 {\n        return 0;"),
    ("code: solve skips the last column",
     "small/src/main.rt",
     "    while c < 4 {\n        let discs = height(cells, c);",
     "    while c < 3 {\n        let discs = height(cells, c);"),
    ("code: solve drops the other player's disc",
     "small/src/main.rt",
     "            next[c * 4 + discs] = player;",
     "            next[c * 4 + discs] = other;"),
    ("code: solve forgets to turn the other player's outcome around",
     "small/src/main.rt",
     "            let mine = 2 - solve(&next, other, empty - 1);",
     "            let mine = solve(&next, other, empty - 1);"),
    ("code: solve keeps the worse outcome",
     "small/src/main.rt",
     "            if mine > best {",
     "            if mine < best {"),
    ("code: main starts with the second player to move",
     "small/src/main.rt",
     "    solve(&cells, 1, 16)",
     "    solve(&cells, 2, 16)"),
    ("code: main ignores the search and says draw",
     "small/src/main.rt",
     "    let cells = [0u8; 16];\n    solve(&cells, 1, 16)",
     "    1"),
    ("contract: main claims a first-player win",
     "small/src/main.rt",
     "    ensures { result ≡ rules.status (rules.game_outcome 4 4) }",
     "    ensures { result ≡ 2 }"),
    ("contract: main claims the 5×4 board",
     "small/src/main.rt",
     "    ensures { result ≡ rules.status (rules.game_outcome 4 4) }",
     "    ensures { result ≡ rules.status (rules.game_outcome 5 4) }"),
    ("lemma: a false fact about outcomes",
     "small/proofs/Facts.antt",
     "pub status_for_other : (o : Outcome) → status (for_other o) ≡ 2 - status o",
     "pub status_for_other : (o : Outcome) → status (for_other o) ≡ status o"),
    ("rules: a win needs only three of the four cells side by side (the proof is of the old rules)",
     "spec/specs/Lib.antt",
     "  (holds board player c r && holds board player (c + 1) r && holds board player (c + 2) r && holds board player (c + 3) r)",
     "  (holds board player c r && holds board player (c + 1) r && holds board player (c + 2) r)"),
]

ALL = BUGS
ONLY = sys.argv[1] if len(sys.argv) > 1 else None  # a word of a bug's name: plant only those
if ONLY:
    BUGS = [bug for bug in BUGS if ONLY in bug[0]]
    if not BUGS:
        sys.exit("no bug has \"%s\" in its name" % ONLY)

def check():
    run = subprocess.run(
        ["bazel", "run", "--ui_event_filters=-info,-stdout,-stderr",
         "--noshow_progress", "//small:small.dev"], capture_output=True, text=True)
    lines = [l for l in (run.stdout + run.stderr).splitlines() if l.startswith("error") or l.startswith("    goal")]
    return run.returncode, lines

code, lines = check()
print(f"unchanged: exit {code}")
if code != 0:
    sys.exit("the unchanged program does not pass, so the planted bugs would show nothing")
accepted = 0
for what, path, old, new in BUGS:
    text = open(path).read()
    if text.count(old) != 1:
        sys.exit(f"{what}: the text to replace occurs {text.count(old)} times in {path}")
    open(path, "w").write(text.replace(old, new))
    try:
        code, lines = check()
    finally:
        open(path, "w").write(text)
    print(f"\n{what}\n  {'REFUSED' if code != 0 else 'ACCEPTED'} (exit {code})")
    for line in lines[:6]:
        print("  " + line.strip()[:160])
    accepted += code == 0
code, lines = check()
print(f"\nunchanged again: exit {code}")
print(f"{len(BUGS)} bugs planted, {len(BUGS) - accepted} refused, {accepted} accepted")
if ONLY:
    sys.exit(0)  # a partial run does not do the whole-build step below

# The trial run above gives no verdict, so one bug also goes through the real build: the program
# that skips the search and returns the right answer. The checker refuses it because the proof on
# file is about the call of `solve`, which is gone.
what, path, old, new = next(bug for bug in ALL if bug[0].startswith("code: main ignores the search"))
text = open(path).read()
open(path, "w").write(text.replace(old, new))
try:
    run = subprocess.run(["bazel", "build", "--noshow_progress", "//small:small"],
                         capture_output=True, text=True)
finally:
    open(path, "w").write(text)
print(f"\nbazel build //small:small with \"{what}\": exit {run.returncode}")
for line in (run.stdout + run.stderr).splitlines():
    if line.startswith(("error", "ERROR", "INFO: Build", "FAILED")) or "goal" in line[:12]:
        print("  " + line.strip().replace(HERE, ".")[:200])

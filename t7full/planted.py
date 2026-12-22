#!/usr/bin/env python3
"""Plants one bug at a time in the 7×6 program of the theorem (t7full), its contracts, the vocabulary or a lemma, and asks the proof checker.

Each bug is one text replacement. For each: apply it, run `bazel run //t7full:t7full.dev`,
print whether the checker refused it and the goals it named, and put the file back (in the copy).
A bug that the checker accepts would mean the contract says less than it seems to. Most of these
are bugs in the shortcuts; the last ones are from the earlier steps and still apply.
It works on a copy of the project under out/ and never changes the checkout. Run from the repo root: python3 t7full/planted.py [WORD], where WORD limits it to the bugs with that word in their name
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import planted_copy
planted_copy.enter("t7full")  # a disposable copy under out/: only the copy is changed

HERE = os.getcwd()  # printed as "." so that the output names no folder of the machine it ran on
M = "t7full/src/main.rt"
L = "shortfacts7/specs/Lib.antt"

BUGS = [
    ("shortcut 1, code: the drop that is answered as a win is the other player's winning drop",
     M, "        if wins(cur, mask, k) {\n            return 2;", "        if wins(cur ^ mask, mask, k) {\n            return 2;"),
    ("shortcut 1, code: a winning drop is answered as a draw",
     M, "        if wins(cur, mask, k) {\n            return 2;", "        if wins(cur, mask, k) {\n            return 1;"),
    ("shortcut 1, code: `wins` takes three in a column for four",
     M, "    if v & (v >> 2) != 0 {", "    if v & (v >> 1) != 0 {"),
    ("shortcut 2, code: one winning drop of the other player is already answered as a loss",
     M, "    if nthreat >= 2 {", "    if nthreat >= 1 {"),
    ("shortcut 2, code: the count goes to two at the first winning drop",
     M, "            nthreat = if nthreat == 0 { 1 } else { 2 };", "            nthreat = 2;"),
    ("shortcut 3, code: with one winning drop of the other player, the column that blocks it is the one left out",
     M, "                if j != only {", "                if j == only {"),
    ("shortcut 3, code: columns are left out as if there were a winning drop to block when there is none",
     M, "            } else if nthreat == 1 {", "            } else if nthreat <= 1 {"),
    ("shortcut 4, code: the cell above is tested for the mover's four, not the other player's",
     M, "            if wins(cur ^ mask, mask | m, j) {", "            if wins(cur, mask | m, j) {"),
    ("shortcut 4, code: the cell tested is the landing cell, not the one above it",
     M, "            if wins(cur ^ mask, mask | m, j) {", "            if wins(cur ^ mask, mask, j) {"),
    ("shortcut 5, code: with every drop losing at once the answer is a draw",
     M, "    if !any {\n        return 0;", "    if !any {\n        return 1;"),
    ("shortcut 5, code: `any` starts as true, so a position with no drop left that does not lose goes on",
     M, "    let mut any = false;", "    let mut any = true;"),
    ("shortcut 6, code: three empty cells are answered as a draw",
     M, "    if empty <= 2 {", "    if empty <= 3 {"),
    ("shortcut 6, code: the draw is answered before the look at the other player's winning drops",
     M, "    // Shortcut 2: the other player has two winning drops, and one drop cannot block both.\n",
        "    if empty <= 2 {\n        return 1;\n    }\n"),
    ("marks, code: the search tries the marked columns and leaves out the others",
     M, "            if !out {", "            if out {"),
    ("marks, code: a mark is set on the next column",
     M, "    skip | (1u64 << c)", "    skip | (2u64 << c)"),
    ("marks, code: the test of a mark reads the bit of the next column",
     M, "    (skip >> c) & 1 != 0", "    (skip >> (c + 1)) & 1 != 0"),
    ("lemma: one winning drop of the other player is said to be a loss",
     L, "→ has_four 6 board (other q) ≡ false → Scan cur mask 7 n only → 2 ≤ n\n    → status (outcome 6 board q) ≡ 0",
        "→ has_four 6 board (other q) ≡ false → Scan cur mask 7 n only → 1 ≤ n\n    → status (outcome 6 board q) ≡ 0"),
    ("lemma: a draw is claimed with three empty cells",
     L, "    → cells ≡ empty_cells 6 board → cells ≢ 0 → cells ≤ 2 → has_four 6 board (other q) ≡ false → n < 2",
        "    → cells ≡ empty_cells 6 board → cells ≢ 0 → cells ≤ 3 → has_four 6 board (other q) ≡ false → n < 2"),
    ("lemma: a drop that completes four is said to win even if the other player already has four",
     L, "pub win_now : (board : Board) (q : Player) (c : ℕ) → has_four 6 board (other q) ≡ false → c < length board\n    → wins board c q ≡ true → status (outcome 6 board q) ≡ 2\nwin_now board q c nothing inside won =",
        "pub win_now : (board : Board) (q : Player) (c : ℕ) → c < length board\n    → wins board c q ≡ true → status (outcome 6 board q) ≡ 2\nwin_now board q c inside won ="),
    ("vocabulary: a threat is counted in a full column too (the code is unchanged)",
     L, "threat who mask c = not (eqb (cell_of mask c) 0) && four_in (bit_or who (cell_of mask c))",
        "threat who mask c = four_in (bit_or who (cell_of mask c))"),
    ("order, code: the order never tries the last column: 3, 2, 4, 1, 5, 0, 0",
     M, "    } else {\n        6\n    }", "    } else {\n        0\n    }"),
    ("table, code: the key leaves out the discs of the player to move",
     M, "    let key = cur + mask + 4432676798593;", "    let key = mask + 4432676798593;"),
    ("table, code: an answer at the top of the window is stored as exact",
     M, "    let kind: u64 = if best >= b {\n        1", "    let kind: u64 = if best >= b {\n        3"),
    ("board, code: a column's mask takes in the spare seventh bit, so a full column still has room",
     M, "    63u64 << (c * 7)", "    127u64 << (c * 7)"),
    ("code: main starts with 41 empty cells",
     M, "    solve(&mut table, 0, 0, 42, 0, 2)", "    solve(&mut table, 0, 0, 41, 0, 2)"),
    ("code: main ignores the search and says win",
     M, "    solve(&mut table, 0, 0, 42, 0, 2)", "    2"),
    ("contract: main claims the outcome of the 4×4 game",
     M, "    ensures { result ≡ rules.status (rules.game_outcome 7 6) }", "    ensures { result ≡ rules.status (rules.game_outcome 4 4) }"),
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
         "--noshow_progress", "//t7full:t7full.dev"], capture_output=True, text=True)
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
    run = subprocess.run(["bazel", "build", "--noshow_progress", "//t7full:t7full"],
                         capture_output=True, text=True)
finally:
    open(path, "w").write(text)
print(f"\nbazel build //t7full:t7full with \"{what}\": exit {run.returncode}")
for line in (run.stdout + run.stderr).splitlines():
    if line.startswith(("error", "ERROR", "INFO: Build", "FAILED")) or "goal" in line[:12]:
        print("  " + line.strip().replace(HERE, ".")[:200])

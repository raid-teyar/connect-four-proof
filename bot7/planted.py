#!/usr/bin/env python3
"""Plants one bug at a time in the bot (bot7), in the search for its next drop (engine7) or in the words
of its promise, and asks the proof checker.

Each bug is one text replacement. For each: apply it, run `bazel run //PKG:PKG.dev`,
print whether the checker refused it and the goals it named, and put the file back.
A bug that the checker accepts would mean the promise says less than it seems to. It works on a copy
of the project under out/ and never changes the checkout. A refusal shows that the proof on file no
longer fits, not that no proof exists.
Run from the repo root: python3 bot7/planted.py [WORD], where WORD limits it to the bugs with that word in their name
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import planted_copy
planted_copy.enter("-".join(["bot7"] + sys.argv[1:2]))  # a disposable copy under out/: only the copy is changed

HERE = os.getcwd()  # printed as "." so that the output names no folder of the machine it ran on
E = "engine7/src/lib.rt"
M = "bot7/src/main.rt"
L = "bot7/specs/Lib.antt"

BUGS = [
    ("next drop: a drop that only draws is taken for one that wins",
     E, "            if theirs == 0 {", "            if theirs <= 1 {"),
    ("next drop: it takes the other player's winning cell, not its own",
     E, "        if wins(cur, mask, k) {\n            return k;", "        if wins(cur ^ mask, mask, k) {\n            return k;"),
    ("next drop: the last column of the order is never tried",
     E, "    let mut i: usize = 0;\n    while i < 7 {\n        let c = order[i];\n        let cell = drop_cell(mask, c);\n        if cell != 0 {\n            let theirs",
        "    let mut i: usize = 0;\n    while i < 6 {\n        let c = order[i];\n        let cell = drop_cell(mask, c);\n        if cell != 0 {\n            let theirs"),
    ("next drop: with no winning drop it answers the first column",
     E, "        i += 1;\n    }\n    7\n}", "        i += 1;\n    }\n    0\n}"),
    ("next drop: the search is told of one empty cell too many",
     E, "let theirs = solve(table, cur ^ mask, mask | cell, empty - 1, 0, 1);", "let theirs = solve(table, cur ^ mask, mask | cell, empty, 0, 1);"),
    ("next drop: the search looks at the position from the wrong side",
     E, "let theirs = solve(table, cur ^ mask, mask | cell, empty - 1, 0, 1);", "let theirs = solve(table, cur | cell, mask | cell, empty - 1, 0, 1);"),
    ("next drop: the sort loses a column",
     E, "            order[y - 1] = c;", "            order[y - 1] = order[y];"),
    ("next drop: the first order names a column twice",
     E, "    let mut order = [3usize, 2, 4, 1, 5, 0, 6];", "    let mut order = [3usize, 2, 4, 1, 5, 0, 5];"),
    ("match: it writes the digit of the column to the left",
     M, "let digit = [49 + c as u8];", "let digit = [48 + c as u8];"),
    ("match: it greets you first",
     M, "    'turn: loop {\n", "    let hello = [104u8, 105, 10];\n    let _ = io::write(OUTPUT, &hello);\n    'turn: loop {\n"),
    ("match: it plays on after a write that failed",
     M, "            _ => return 1,\n        }\n        let cell", "            _ => {}\n        }\n        let cell"),
    ("match: it looks for your four in a row, not its own",
     M, "        if alignment(cur ^ mask) {", "        if alignment(cur) {"),
    ("match: it never sees that it has won, and goes on",
     M, "        if alignment(cur ^ mask) {", "        if false {"),
    ("match: the next game starts in the first column",
     M, "            empty = 42;\n            c = opening;", "            empty = 42;\n            c = 0;"),
    ("match: the next game starts with one cell too few",
     M, "            empty = 42;\n            c = opening;", "            empty = 41;\n            c = opening;"),
    ("match: it takes the digit 8 for a column",
     M, "if byte >= 49 && byte < 56 {", "if byte >= 49 && byte < 57 {"),
    ("match: it lets you drop into a full column",
     M, "                if there != 0 {", "                if there != 0 || byte == 52 {"),
    ("match: it ignores your drops into the first column",
     M, "if byte >= 49 && byte < 56 {", "if byte > 49 && byte < 56 {"),
    ("match: it gives up after your first drop",
     M, "        c = winning_move(table, cur, mask, empty);", "        return 0;"),
    ("match: it answers your drop with the same column",
     M, "        c = winning_move(table, cur, mask, empty);\n        if c == 7 {\n            return 2;\n        }", "        c = 3;"),
    ("match: the end of the input is reported as a failure",
     M, "                Ok(0) => return 0,", "                Ok(0) => return 1,"),
    ("start: it opens in the middle column without a search, which is the right drop",
     M, "    let opening = winning_move(&mut table, 0, 0, 42);", "    let opening = 3usize;"),
    ("start: with no winning first drop it would start anyway",
     M, "    if opening == 7 {\n        return 2;\n    }", "    let opening = if opening == 7 { 3 } else { opening };"),
    ("promise: you, not the bot, are the one who is winning",
     L, "Winning board you = outcome 6 board second ≡ loss", "Winning board you = outcome 6 board second ≡ win"),
    ("promise: a game may never be over",
     L, "      → has_four 6 board first ≡ true\n      → Match written read (empty 7) bot", "      → has_four 6 board second ≡ true\n      → Match written read (empty 7) bot"),
]

ALL = BUGS
ONLY = sys.argv[1] if len(sys.argv) > 1 else None  # a word of a bug's name: plant only those
if ONLY:
    BUGS = [bug for bug in BUGS if ONLY in bug[0]]
    if not BUGS:
        sys.exit("no bug has \"%s\" in its name" % ONLY)

def check(target="//bot7:bot7.dev"):
    run = subprocess.run(
        ["bazel", "run", "--ui_event_filters=-info,-stdout,-stderr",
         "--noshow_progress", target], capture_output=True, text=True)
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
        # A trial run of the bot takes the search's contract as given, so a bug in the search is for its own.
        code, lines = check("//engine7:engine7.dev" if path == E else "//bot7:bot7.dev")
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
# that opens in the middle column without a search. That is the right drop, but nothing says so.
what, path, old, new = next(bug for bug in ALL if bug[0].startswith("start: it opens in the middle column"))
text = open(path).read()
open(path, "w").write(text.replace(old, new))
try:
    run = subprocess.run(["bazel", "build", "--noshow_progress", "//bot7:bot7"],
                         capture_output=True, text=True)
finally:
    open(path, "w").write(text)
print(f"\nbazel build //bot7:bot7 with \"{what}\": exit {run.returncode}")
for line in (run.stdout + run.stderr).splitlines():
    if line.startswith(("error", "ERROR", "INFO: Build", "FAILED")) or "goal" in line[:12]:
        print("  " + line.strip().replace(HERE, ".")[:200])

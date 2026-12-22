#!/usr/bin/env python3
"""What the checker still asks for when the bot opens in the middle column without a search.

The middle is the right first drop, and `planted.py` shows that this version is refused. But there the
proof on file no longer fits the program, and that alone would be a reason. So this script also takes out
the parts of the proof that speak of the search, in a copy of the project under out/. What is left
open is then only what this program really owes. Run from the repo root: python3 bot7/middle.py
"""
import os, subprocess, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import planted_copy
planted_copy.enter("bot7-middle")
HERE = os.getcwd()

path = "bot7/src/main.rt"
text = open(path).read()
old = """    let opening = winning_move(&mut table, 0, 0, 42);
    if opening == 7 {
        return 2;
    }
"""
assert text.count(old) == 1
open(path, "w").write(text.replace(old, "    let opening = 3usize;\n"))

path = "bot7/proofs/Lib.antt"
text = open(path).read()
def cut(text, start, end):
    i, j = text.index(start), text.index(end)
    assert i < j
    return text[:i] + text[j:]
text = cut(text, "pub main-winning_move-opening-requires-clause-position {", "-- Neither player has four on the empty board.")
text = cut(text, "-- No drop wins the empty board", "pub main-returns {")
for name in ("main-returns-then-opening-eq7-goal, ", "main-winning_move-opening-requires-clause-position-goal, ",
             "main-winning_move-opening-requires-clause-sound-goal,", "main-serve-requires-goal,"):
    assert text.count(name) == 1, name
    text = text.replace(name, "")
open(path, "w").write(text)

run = subprocess.run(["bazel", "run", "--ui_event_filters=-info,-stdout,-stderr",
                      "--noshow_progress", "//bot7:bot7.dev"], capture_output=True, text=True)
print(f"the bot that opens in the middle column without a search: exit {run.returncode}")
print((run.stdout + run.stderr).replace(HERE, ".").rstrip())

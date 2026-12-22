#!/usr/bin/env python3
"""Times the bot's answer to every way the other side can play its first three drops (7 × 7 × 7 games).

The later a drop, the smaller the search for it, so the slow answers are at the start of a game, and
the table keeps what one game searched for the next. Each game is played on with drops chosen at
random until the bot has won it. The board here is only a count of discs in each column: referee.py
is the one that checks the rules. From the repo root, after `bazel build //bot7:bot7`:

    python3 bot7/openings.py bazel-bin/bot7/bot7 [SEED]
"""
import itertools, os, random, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from referee import four, drop, legal, W, H

def main():
    rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1)
    bot = subprocess.Popen([sys.argv[1]], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    since = time.monotonic()
    openings = list(itertools.product(range(W), repeat=3))
    rng.shuffle(openings)
    waits = {}
    for game, opening in enumerate(openings):
        grid, moves, replies = [[None] * H for _ in range(W)], "", 0
        while True:
            digit = bot.stdout.read(1)
            took = time.monotonic() - since
            if game == 0 and not moves:
                print(f"first drop, column {digit.decode()}, after {took:.1f} s", flush=True)
            elif moves:
                waits.setdefault(replies, []).append((took, moves))
            drop(grid, int(digit) - 1, "bot")
            moves += digit.decode()
            if four(grid, "bot"):
                break
            c = opening[replies] if replies < 3 and opening[replies] in legal(grid) else rng.choice(legal(grid))
            drop(grid, c, "you")
            moves += str(c + 1)
            replies += 1
            since = time.monotonic()
            bot.stdin.write(str(c + 1).encode())
    bot.kill()
    print(f"{len(openings)} games, one for each first three replies")
    for replies, times in sorted(waits.items()):
        times.sort()
        took, moves = times[-1]
        print(f"answers to reply {replies:2}: {len(times):4}, median {times[len(times) // 2][0] * 1000:6.2f} ms, slowest {took * 1000:8.2f} ms after {moves}")

main()

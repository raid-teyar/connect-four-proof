#!/usr/bin/env python3
"""Plays the proved bot against scripted opponents and checks every drop with rules of its own.

The proof says that the bot wins every game. This is a test of the same claim from the outside: the
rules are written again here, on a plain grid, and share nothing with the program or its proof. It
also times each answer. From the repo root, after `bazel build //bot7:bot7`:

    python3 bot7/referee.py bazel-bin/bot7/bot7 [GAMES] [SEED] [FILE]

FILE gets every game, one a line: the opponent and the drops, bot first.

It stops at the first drop that is illegal, the first game that the bot does not win, and the first
byte that is not a digit from 1 to 7. Exit status 0 means that none of this happened.
"""
import random, subprocess, sys, time

W, H = 7, 6

def four(grid, who):
    """Does `who` have four in a row? grid[c][r], row 0 at the bottom, None for an empty cell."""
    for c in range(W):
        for r in range(H):
            for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)):
                cells = [(c + i * dc, r + i * dr) for i in range(4)]
                if all(0 <= x < W and 0 <= y < H and grid[x][y] == who for x, y in cells):
                    return True
    return False

def height(grid, c):
    return sum(1 for cell in grid[c] if cell is not None)

def drop(grid, c, who):
    r = height(grid, c)
    assert r < H, f"column {c + 1} is full"
    grid[c][r] = who

def lift(grid, c):
    grid[c][height(grid, c) - 1] = None

def legal(grid):
    return [c for c in range(W) if height(grid, c) < H]

def completes(grid, c, who):
    drop(grid, c, who)
    yes = four(grid, who)
    lift(grid, c)
    return yes

def anyhow(grid, rng):
    return rng.choice(legal(grid))

def careful(grid, rng):
    """Takes a win, blocks one, and otherwise avoids handing one over."""
    options = legal(grid)
    for who in ("you", "bot"):
        for c in options:
            if completes(grid, c, who):
                return c
    safe = []
    for c in options:
        drop(grid, c, "you")
        if not any(completes(grid, d, "bot") for d in legal(grid)):
            safe.append(c)
        lift(grid, c)
    return rng.choice(safe or options)

def value(grid, depth, who, alpha, beta):
    """Looks `depth` drops ahead: 1 if `who`, to move, wins by then, -1 if they lose, else 0."""
    options = legal(grid)
    if not options:
        return 0
    for c in options:
        if completes(grid, c, who):
            return 1
    if depth == 0:
        return 0
    best = -1
    for c in sorted(options, key=lambda c: abs(c - 3)):
        drop(grid, c, who)
        best = max(best, -value(grid, depth - 1, "bot" if who == "you" else "you", -beta, -alpha))
        lift(grid, c)
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best

def ahead(grid, rng):
    """Looks four drops ahead."""
    scored = []
    for c in legal(grid):
        drop(grid, c, "you")
        scored.append((1 if four(grid, "you") else -value(grid, 3, "bot", -1, 1), -abs(c - 3), rng.random(), c))
        lift(grid, c)
    return max(scored)[3]

OPPONENTS = {"any legal column": anyhow, "wins and blocks when it can": careful, "looks four drops ahead": ahead}

def main():
    binary = sys.argv[1]
    games = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    rng = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 1)
    log = open(sys.argv[4], "w") if len(sys.argv) > 4 else None
    begin = time.monotonic()
    bot = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    waits, lengths, lines, tally = [], [], set(), {name: 0 for name in OPPONENTS}
    junk = b"0 89\nxyz\r\t"
    first_answer = None
    for game in range(games):
        name = list(OPPONENTS)[game % len(OPPONENTS)]
        grid = [[None] * H for _ in range(W)]
        moves = ""
        since = begin if game == 0 else time.monotonic()
        while True:
            byte = bot.stdout.read(1)
            took = time.monotonic() - since
            if len(byte) != 1 or byte not in b"1234567":
                sys.exit(f"RESULT: FAIL: the bot wrote {byte!r} after {moves!r} (exit status {bot.poll()})")
            if first_answer is None:
                first_answer = took
                print(f"first drop, column {byte.decode()}, after {took:.1f} s", flush=True)
            else:
                waits.append((took, moves))
            c = int(byte) - 1
            if c not in legal(grid):
                sys.exit(f"RESULT: FAIL: column {c + 1} is full after {moves!r}")
            drop(grid, c, "bot")
            moves += byte.decode()
            if four(grid, "bot"):
                break
            if not legal(grid):
                sys.exit(f"RESULT: FAIL: a full board and no winner: {moves}")
            c = OPPONENTS[name](grid, rng)
            # Now and then, bytes that are no legal drop come first: the bot has to ignore them.
            if rng.random() < 0.1:
                full = [str(d + 1).encode() for d in range(W) if d not in legal(grid)]
                bot.stdin.write(bytes(rng.choices(junk, k=3)) + b"".join(full))
            drop(grid, c, "you")
            moves += str(c + 1)
            if four(grid, "you"):
                sys.exit(f"RESULT: FAIL: the bot lost: {moves}")
            since = time.monotonic()
            bot.stdin.write(str(c + 1).encode())
        tally[name] += 1
        lengths.append(len(moves))
        lines.add(moves)
        if log:
            print(f"{list(OPPONENTS).index(name)} {moves}", file=log, flush=True)
        if game < 6:
            print(f"game {game + 1}, against '{name}': {moves}, the bot wins", flush=True)
    bot.stdin.close()
    bot.stdout.read(1)  # the first drop of the next game, or the end
    status = bot.wait(timeout=60)
    waits.sort()
    print(f"{games} games, {len(lines)} of them different, the bot won every one: " + ", ".join(f"{n} against '{k}'" for k, n in tally.items()))
    print(f"drops in a game: {min(lengths)} to {max(lengths)}, {sum(lengths) / len(lengths):.1f} on average")
    print(f"answers after the first drop: {len(waits)}, median {waits[len(waits) // 2][0] * 1000:.2f} ms, 99% within {waits[len(waits) * 99 // 100][0]:.2f} s, slowest {waits[-1][0]:.2f} s (after {waits[-1][1]!r})")
    print(f"the input ended and the bot exited with status {status}")
    if status != 0:
        sys.exit("RESULT: FAIL: the status is not 0")
    print("RESULT: PASS")

if __name__ == "__main__":
    main()

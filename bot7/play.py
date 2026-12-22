#!/usr/bin/env python3
"""Play against the proved bot in a terminal: python3 bot7/play.py [BINARY]

This script only draws the board and passes your digits on. It is not proved, and nothing rests on it:
the bot itself keeps the game, and its promise is about the digits that go in and out of it. The bot
moves first. Its first search takes a few minutes and 512 MiB; after that it answers at once, for as many
games as you like. Type a column from 1 to 7, or q to stop.
"""
import subprocess, sys, threading, time

W, H = 7, 6
RED, YELLOW, BLUE, OFF = "\033[91m", "\033[93m", "\033[94m", "\033[0m"

def draw(grid, last=None):
    print()
    for r in reversed(range(H)):
        row = ""
        for c in range(W):
            cell = grid[c][r] if r < len(grid[c]) else None
            mark = {None: "·", "bot": RED + "●" + OFF, "you": YELLOW + "●" + OFF}[cell]
            row += f"[{mark}]" if (c, r) == last else f" {mark} "
        print(f"  {BLUE}|{OFF}{row}{BLUE}|{OFF}")
    print("   " + "".join(f" {c + 1} " for c in range(W)))

def four(grid, who):
    at = lambda c, r: 0 <= c < W and 0 <= r < len(grid[c]) and grid[c][r] == who
    return any(all(at(c + i * dc, r + i * dr) for i in range(4))
               for c in range(W) for r in range(H) for dc, dr in ((1, 0), (0, 1), (1, 1), (1, -1)))

def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else "bazel-bin/bot7/bot7"
    bot = subprocess.Popen([binary], stdin=subprocess.PIPE, stdout=subprocess.PIPE, bufsize=0)
    answer = []

    def listen():
        answer.append(bot.stdout.read(1))

    def next_drop(first):
        answer.clear()
        reader = threading.Thread(target=listen, daemon=True)
        reader.start()
        since = time.monotonic()
        while reader.is_alive():
            reader.join(0.5)
            if reader.is_alive() and sys.stdout.isatty():
                what = "searching the empty board" if first else "thinking"
                print(f"\r  the bot is {what}, {time.monotonic() - since:.0f} s ", end="", flush=True)
        if sys.stdout.isatty():
            print("\r" + " " * 50 + "\r", end="")
        if not answer[0]:
            sys.exit(f"the bot has stopped (exit status {bot.wait()})")
        return int(answer[0]) - 1

    games = 0
    while True:
        grid = [[] for _ in range(W)]
        while True:
            c = next_drop(games == 0 and not any(grid))
            grid[c].append("bot")
            draw(grid, (c, len(grid[c]) - 1))
            if four(grid, "bot"):
                games += 1
                print(f"\n  {RED}the bot has four in a row{OFF} (games won so far: {games})\n")
                break
            while True:
                try:
                    said = input("  your column, 1 to 7: ").strip()
                except EOFError:
                    said = "q"
                if said == "q":
                    bot.kill()
                    return
                if len(said) == 1 and said in "1234567" and len(grid[int(said) - 1]) < H:
                    break
                print("  that is not a column with room")
            grid[int(said) - 1].append("you")
            bot.stdin.write(said.encode())

main()

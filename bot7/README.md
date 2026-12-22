# The bot that moves first and always wins

`bot7` plays Connect Four on the 7×6 board. It moves first. It writes a digit from 1 to 7 for each of its
drops and reads one for each of yours, for as many games as you like.

The promise, checked by Rattle's proof checker before there is an executable: **whatever you send it, in
every game it plays you never have four in a row, the board never fills up without a winner, and a
game ends only when the bot has four in a row.**

## Play

Ready built, on 64-bit Linux with Python 3 and a processor from Intel since 2013 (Haswell) or from AMD
since 2017 (Zen):

```
curl -L https://github.com/raid-teyar/connect-four-proof/releases/download/bot-1/connect-four-bot.tar.gz | tar xz
python3 connect-four-bot/play.py
```

Or build it yourself with Rattle, which checks the proof on the way:

```
bazel build //bot7:bot7
python3 bot7/play.py
```

The `bot7` in the download is the executable that the proving build in
[`../artifacts/bot7-proving-build.txt`](../artifacts/bot7-proving-build.txt) made. Its sha256 is
`9f8ef2f9306454ba7a68d9bd611e398ce877d5d8660d06f8d0d28914031f9864`. Two builds in two folders here gave the
same bytes, so compare it with yours: `sha256sum bazel-bin/bot7/bot7`.

The first drop takes about three minutes and 512 MiB, because the program searches the empty board first.
Later answers come at once: that search has already found a drop for nearly everything you can do. `play.py` draws the board and passes your digits on. It is not proved, and nothing
rests on it.

## What exactly is proved

`main`'s contract names two things from [`specs/Lib.antt`](specs/Lib.antt), which is short and meant to be
read, and which rests on the frozen rules in [`//spec`](../spec/specs/Lib.antt):

- `Playing`, after every system call that the program completes. The bytes written and read so far
  are a `Match`: one game after another, legal drops only, the bot first, with the bytes that are no
  legal drop ignored. In it the bot is winning by the rules' own `outcome`, you don't have four in a
  row, and the board has an empty cell unless the bot has four. The program does nothing but read its
  input and write its output.
- `Exits`, if it ends. Status 0: the input has ended. Status 1: a read or a write failed. Status 2: it
  has done nothing, because the first player can't win the empty board. So a run that has written one
  digit never ends with 2.

The bot does not know in advance that the first player wins. The checker did not work that out either.
The program searches the empty board when it starts, and only if it finds a winning drop does it write
one. From then on the promise holds.

How the proof goes: `//engine7` has the search of the 7×6 theorem, made faster in two places, and
`winning_move`, which is proved to answer with a legal drop after which the other player has lost, or to say that there is
none. `//playfacts` has the reason why that is enough: if you have lost by the rules' `outcome`, then
after any legal drop of yours the bot wins again. `proofs/States.antt` says what is true at each moment
of the program, and what one read, one write and one drop do to it.

## What is not proved

- That it answers within some time, or that it answers at all. The search for a drop is proved to
  end. That the program as a whole goes on is not something that the contract says.
- That it wins as fast as possible. It takes a four in a row that it can complete at once, and otherwise
  any drop that keeps the win.
- Enough memory and stack. A run that crashes breaks no promise about what it wrote before.
- The usual ground: Rattle's checker and backend, its model of x86-64 and Linux, and the rules file
  being Connect Four.

## Checks from the outside

- `referee.py` plays the executable against scripted opponents, with rules written again on a plain
  grid, and checks every drop.
- `openings.py` times the answer to every way you can play your first three drops.
- `planted.py` plants bugs in the bot, the search for its next drop and the words of the promise,
  and asks the checker about each.
- `middle.py` lets the bot open in the middle column without a search, which is the right drop, and prints
  the one thing that the checker then finds unproved.

What they printed here is in [`../artifacts/`](../artifacts), in the files that start with `bot7`.

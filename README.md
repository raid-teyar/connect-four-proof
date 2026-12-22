# Connect Four, proved in Rattle

Whoever goes first in Connect Four can always win. This is a program that says so, together with a
proof that its answer is right.

It is written in [Rattle](https://github.com/anthropics/rattle), Anthropic's new programming language
(a research preview). In Rattle you can write down what a program must do, and a build with proofs on
is refused until the program is proved to do that, down to the machine code.

<img src="docs/first-player-wins.png" alt="A full Connect Four board under the words: First player wins, if both sides play perfectly" width="300">

## What is proved

The program takes no input and prints nothing. Its answer is its exit status: 0 if the first player
loses, 1 for a draw, 2 if the first player wins. This is the promise on its `main`, and the whole
theorem:

```rust
#[total]
fn main() -> u8
    ensures { result ≡ rules.status (rules.game_outcome 7 6) }
```

`rules` is [153 lines that define Connect Four](spec/specs/Lib.antt): the board, a drop, four in a
row, and who wins when both sides play as well as they can. The checker accepted that promise with no
axiom. Then I ran the program. After about 9 minutes it exited with **2**: the first player wins.

The search is full of tricks to make it that fast. You don't have to trust any of them, or even read
them. They are covered by the proof, and the promise is only about the answer.

## Check it yourself

**1. Read the rules.** This is the part no checker can do for you: if those 153 lines are not Connect
Four, the proof is about some other game. [spec/README.md](spec/README.md) goes through them one
definition at a time and lists the choices most worth a second look.

**2. Build the proof.** You need x86-64 Linux and Rattle built from source, side by side with this
folder. Building Rattle is the slow part: its README says four to six hours on 12 cores with 32 GiB
of memory (it took 1 h 21 min on my 16-core desktop). It lists what to install first.

```sh
git clone https://github.com/anthropics/rattle
git -C rattle checkout 3237c1496bb7566637d2bacf51c67d8c984d4e56
(cd rattle/antt && rustup target add x86_64-unknown-linux-musl)
(cd rattle/rattle && ./bootstrap.sh)

git clone https://github.com/raid-teyar/connect-four-proof
cd connect-four-proof
```

Start with the 4×4 board. It is plain minimax with no tricks, its answer is a draw, and it takes a
few minutes in all:

```sh
tools/prove.sh small 1
```

Then the real one. The proof builds in about 2 minutes. The run takes 9 to 10 and needs 512 MiB:

```sh
tools/prove.sh t7full norun
tools/run-once.sh bazel-bin/t7full/t7full 2
```

`prove.sh` starts from a clean build and fails if the proof uses an axiom, if the rules file has
changed, or if the program is not the one that was checked. My own runs are in
[artifacts/](artifacts).

**3. Try to break it.** `python3 t7full/planted.py` plants 28 bugs, one at a time, in a copy of the
program, its lemmas and the rules, and asks the checker about each. All 28 are refused. Add your own to
the list. If you find one that should be refused and isn't, open an issue. I want to see it.

## Play against it

[`bot7/`](bot7/README.md) is a second program, with a promise of its own: it moves first, and it never
loses or draws a game, whatever you play. You don't need Rattle to play it. On 64-bit Linux with Python 3:

```sh
curl -L https://github.com/raid-teyar/connect-four-proof/releases/download/bot-1/connect-four-bot.tar.gz | tar xz
python3 connect-four-bot/play.py
```

It needs 512 MiB and a processor from Intel since 2013 (Haswell) or from AMD since 2017 (Zen). To play the one
you built yourself, with the Rattle build from above:

```sh
bazel build //bot7:bot7
python3 bot7/play.py
```

It thinks for about three minutes before its first drop. It doesn't know that the first player can win,
so it searches the empty board, and it makes a drop only if it finds one that wins. After that it answers
at once. In a test match against three simple scripted opponents it won all 3,000 games.

Its promise is about the whole program: after every byte it reads or writes, the game so far is a legal
one, the bot is winning it, and you don't have four in a row. It does not promise to answer quickly, or to
win in as few moves as possible. [`bot7/README.md`](bot7/README.md) has the exact words.

## What this rests on

- The rules file being Connect Four.
- Rattle: its front end, its compiler and its proof checker, and its model of x86-64 and Linux. They
  are new. Rattle's
  [threat model](https://github.com/anthropics/rattle/blob/main/rattle/docs/THREAT_MODEL.md) says what
  is trusted and what is known to be missing.
- The build and the run being honest, and the hardware doing what it should.

## What it does not show

- **That the program always finishes.** The promise covers every normal exit. A Rattle program can
  still run out of stack or memory and be killed, and then it has given no answer.
- **How to win.** The theorem says who wins from the empty board: not in how many moves, and not which
  move to play. That is what the bot is for.
- **That the checker worked out the 2.** The proof says that whatever the program exits with is the
  true result. The 2 comes from running it.

## The result is not new

James D. Allen and Victor Allis each solved Connect Four in 1988, with rules and strategies and not
by trying every game, and John Tromp later confirmed it by brute force. The proof is the new part. To
my knowledge this is the first zero-axiom proof that an x86-64 executable returns the value of the
empty 7×6 board. [docs/prior-work.md](docs/prior-work.md) has the closest work I found, including Lean
proofs for narrower boards. If you know of something closer, tell me and I'll correct this.

## How it works

[docs/how-it-works.md](docs/how-it-works.md) explains the search and what had to be proved about each
trick, for programmers who have never used a proof checker.

| Folder | What is in it |
|---|---|
| `spec/` | the rules: the one part to trust |
| `t7full/` | the 7×6 program and its proof |
| `bot7/` | the bot and its proof |
| `small/` | the 4×4 program and its proof, a good place to start reading |
| `facts/`, `bitfacts7/`, `tablefacts7/`, `searchfacts/`, `shortfacts7/` | lemmas: about the rules, the bitboard, the table, the order of the columns and the shortcuts |
| `engine7/`, `playfacts/` | the bot's search, made faster, and lemmas about winning drops |
| `tools/`, `artifacts/` | the scripts above, and what they printed here |

License: Apache 2.0, the same as Rattle.

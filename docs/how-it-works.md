# How it works

For programmers who know what a game search is, or can guess, and have never used a proof checker.

## The idea

A solver for Connect Four is easy to write and hard to trust. The simple version tries every game
and would never finish. The fast version is full of tricks, and a bug in one of them doesn't crash:
it gives a wrong answer with a straight face.

So the program is split in two:

- [`spec/specs/Lib.antt`](../spec/specs/Lib.antt) says what the right answer *is*. It is written to be
  read. It tries every game and nobody will ever run it on a real board.
- [`t7full/src/main.rt`](../t7full/src/main.rt) finds that answer fast.

The proof connects them: whatever the fast one returns is what the readable one means.

## Contracts

Every function in the fast program has a contract, checked like a type. This is the smallest one that
does real work:

```rust
fn alignment(pos: u64) -> bool
    ensures { result ≡ bits.four_in pos }
```

A set of discs is one 64-bit word, one bit for each cell, and "is there four in a row?" is a few
shifts and ANDs. The rules file asks the same question by going through the cells. A lemma
(`four_in_is`) says that the two always agree, for every board of 7 columns and 6 rows.

After that, no other part of the proof has to think about shifts again.

## The tricks, and what each one had to prove

**Alpha-beta.** The search doesn't always find the true value of a position. It is given a window, and
if the value is outside it, it stops early with a bound. So what does its answer mean? Three lines
([`facts`](../facts/specs/Lib.antt)):

```
Within value alpha beta result =
  (result ≤ alpha → value ≤ result) × (beta ≤ result → result ≤ value)
    × (alpha < result → result < beta → result ≡ value)
```

At or below the window: the true value is no larger. At or above it: no smaller. Strictly inside:
exactly that. `main` starts with the whole range as its window, where that is the same as "the answer
is right".

**The table.** Positions come up again and again by different move orders, so their answers are kept in
a table of 67,108,864 entries. This is where a game solver usually goes wrong: two positions
share a slot, and one gets the other's answer. The rule that keeps it honest is one sentence:

> Every entry is true of any position that has its key.

An empty table obeys it, every write keeps it, and one lemma (`key_unique`) says that a key belongs to
one position only. That is all. The hash function and the replacement policy don't appear in the proof,
because a bad hash can only make the program slow, never wrong.

**Trying the middle first.** Good moves tend to be in the middle, and finding one early lets the search
skip the rest. The proof needs two facts: the order visits every column, and the best of a set of
moves is the same in any order.

**Six shortcuts.** Before searching a position, the program looks for a quick answer:

| | If… | then… | Lemma |
|---|---|---|---|
| 1 | I have a drop that makes four | I win | `win_now` |
| 2 | you have two such drops | I lose: I can only block one | `two_threats` |
| 3 | you have one | I have to block it, so every other column is out | `bad_loses` |
| 4 | my drop would let you make four on top of it | that column is out | `bad_loses` |
| 5 | no column is left | I lose | `none_left` |
| 6 | there are at most two empty cells and I have a safe drop | it is a draw | `last_two` |

Each one is a small claim about the rules of Connect Four, and each one is proved from the rules file.
Try to change the last one to three empty cells, and the checker answers with a counterexample:
`cells = 3`.

## Loops and recursion

A loop needs a sentence that is true each time around (its invariant), and a number that goes down so
that it must end. They are in
[`t7full/proofs/Invariants.antt`](../t7full/proofs/Invariants.antt), 41 lines. For the recursion the
number is the count of empty cells: each drop fills one, so the calls are at most 42 deep below the
first.

## What the checker does with this

The compiler turns the contracts into 116 goals. An automatic tactic proves 91 of them. The other 25
are answered in [`t7full/proofs/Lib.antt`](../t7full/proofs/Lib.antt), using the lemmas in the `*facts`
folders. If one is left open, there is no executable.

## The bot

`t7full` is right about one number. [`bot7`](../bot7) has to be right for as long as somebody plays
against it, so its promise is about everything it reads and writes
([`bot7/specs/Lib.antt`](../bot7/specs/Lib.antt)):

```rust
#[never_panics]
fn main() -> u8
    always io { specs.Own specs.Playing io.log }
    ensures io { specs.Exits result (specs.all_calls io.log) }
```

`always` means after every system call, not only at the end. `Playing` says that the bytes so far are a
match, one game after another with legal drops only, and that the bot is winning in it:

```
Winning board bot = outcome 6 board first ≡ win
Winning board you = outcome 6 board second ≡ loss
```

The proof goes around in a circle. If you have lost by the rules, then every legal drop of yours leaves a
position that the bot wins. The search then finds a drop after which you have lost again. So one turn
brings back what it started with, and that is the loop's invariant.

The circle has to start somewhere. That the first player can win is not in the proof: the program searches
the empty board first and writes nothing unless it finds a winning drop. A version that skips the search
and opens in the middle column plays the right drop, and the checker refuses it.

## Where to start reading

[`small/`](../small) is the same theorem on a 4×4 board with none of the tricks: 147 lines of plain
minimax. If you can follow that one, `t7full/` is the same shape with more lemmas.

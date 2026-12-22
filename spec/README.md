# The rules of Connect Four, as the proofs use them

[`specs/Lib.antt`](specs/Lib.antt) is the one file a reader has to trust. A theorem in this project
says "this program's exit status is `status (game_outcome WIDTH HEIGHT)`", and that file says what
`game_outcome` means. The search code, its tricks and its proofs need no trust: the proof checker
reads those.

The file is 153 lines: 71 lines of definitions, 6 lines of imports, 48 lines of comments and 28
blank lines. Counted with:

```
wc -l spec/specs/Lib.antt                            # 153
grep -v -E '^\s*(--.*)?$' spec/specs/Lib.antt | wc -l   # 77: definitions and imports
grep -c -E '^from ' spec/specs/Lib.antt              # 6
```

## Reading it

It is written in AnTT, the language of Rattle's contracts and proofs. Four things are enough to
read it:

- `f x y` is the function `f` applied to `x` and `y`. `λ c. e` is the function that takes `c` to `e`.
- A definition is a type line (`name : A → B → C` takes an `A` and a `B` and gives a `C`) and then
  one line for each shape of its arguments. `zero` is 0 and `suc n` is `n + 1`, so a pair of lines
  for `zero` and `suc n` covers every number. `[]` is the empty list and `x ∷ rest` a list that
  starts with `x`.
- `ℕ` is the natural numbers, with no largest number. `a - b` is 0 when `b` is larger than `a`.
- `cond test a b` is `a` if `test` is true, else `b`. `&&` is "and", `||` is "or".

The file uses ten functions from AnTT's library. Their definitions are part of what a reader
trusts. They are short (the library's `lib/native/src/List.antt`, `lib/native/src/Bool.antt`,
`lib/src/Bool.antt` and `lib/src/List.antt`):

| Name | What it is |
|---|---|
| `length list` | how many items the list has |
| `get_or list i d` | item number `i` (from 0), or `d` if the list is too short |
| `get_elem? list i` | `some x` if item number `i` is `x`, or `none` if the list is too short |
| `set list i x` | the list with item number `i` replaced by `x` (unchanged if it is too short) |
| `replicate n x` | the list of `n` copies of `x` |
| `a ++ b` | list `a` followed by list `b` |
| `ltb a b` | is `a` less than `b`? |
| `cond`, `&&`, `\|\|` | as above |

## Each definition, and the rule it states

| Lines | Definition | The rule, in plain words |
|---|---|---|
| 19–21 | `Player` | There are two players, `first` and `second`. |
| 23–25 | `other` | The other player. |
| 28–29 | `Column` | A column is the pile of discs in it, from the lowest up. |
| 32–33 | `Board` | A board is its columns from left to right. The number of columns is its width. |
| 36–37 | `empty width` | The board with that many columns and no disc in any. |
| 40–41 | `column board c` | Column number `c`, counted from 0 at the left. (For a `c` past the last column it says "an empty pile". No rule drops a disc there: see `legal`.) |
| 46–47 | `legal height board c` | A drop into column `c` is allowed if `c` is a column of the board and that column holds fewer than `height` discs. |
| 50–51 | `play board c player` | The disc lands on top of column `c`'s pile. Nothing else changes. |
| 56–61 | `is_disc_of player cell` | Is the cell's content a disc of this player? An empty cell is nobody's. |
| 65–66 | `holds board player c r` | Does the cell in column `c`, row `r` (from 0 at the bottom) hold this player's disc? A cell above the pile, or off the board, holds nothing. |
| 70–79 | `four_at board player c r` | Four of this player's discs in a line: four side by side from (`c`, `r`) to the right, or four stacked from (`c`, `r`) up, or four on the diagonal from (`c`, `r`) up and right, or four on the other diagonal, from (`c + 3`, `r`) up and left to (`c`, `r + 3`). |
| 82–84 | `some_below n test` | Is `test` true for one of the numbers 0 to `n - 1`? |
| 88–89 | `has_four height board player` | Does this player have four in a row anywhere: is `four_at` true for some column `c` of the board and some row `r` below `height`? |
| 94–97 | `Outcome` | A game ends for a player as a `loss`, a `draw` or a `win`. |
| 100–103 | `for_other` | My loss is your win, and a draw is a draw for both. |
| 106–111 | `better` | The better of two outcomes: a win beats a draw, and a draw beats a loss. |
| 116–119 | `best_drop height board after columns` | The best outcome over the legal drops into columns 0 to `columns - 1`, where `after c` is the outcome of dropping into column `c`. |
| 123–132 | `outcome_with empties height board player` | The outcome for `player`, who is to move, with best play on both sides. If the other player (who moved last) has four in a row, it is a loss. If not and no cell is empty, it is a draw. If not and some cell is empty, the player to move takes the legal drop with the best outcome, and a drop's outcome for them is the outcome of the position after it for the other player, turned around. |
| 135–137 | `empty_cells height board` | The number of empty cells: the room left in each column, added up. |
| 140–141 | `outcome height board player` | `outcome_with`, given the board's real number of empty cells. |
| 146–147 | `game_outcome width height` | The outcome of the game from the empty board, for the player who moves first. |
| 150–153 | `status` | An outcome as an exit status: 0 for a loss, 1 for a draw, 2 for a win. |

So `status (game_outcome 7 6)` is the answer for the standard board, seven columns of six cells: 2 if
the player who moves first wins with best play. The 4×4 program's answer is `status (game_outcome 4 4)`.

## Checked examples

[`proofs/Examples.antt`](proofs/Examples.antt) has 20 small examples that the proof checker runs:
four in a row in each of the four directions (and not for the other player), three in a row not
counting, a legal drop and two illegal ones, a won, a drawn and a lost position on a board one row
high, and the game on a 2×2 and a 3×2 board. They are no part of the rules. They are there because
a wrong rule would most likely show up in one of them.

## Choices worth a second look

If the rules file is wrong somewhere, it is most likely near one of these.

1. **The count of empty cells is passed along beside the board.** AnTT accepts a recursive
   definition only if some argument gets smaller in a way it can see, so `outcome_with` takes the
   number of empty cells as its first argument and counts it down. A reader has to believe that
   the count stays right: `outcome` starts it from `empty_cells`, and each legal drop fills one
   cell. The second half is proved, as `empty_cells_play` in `small/proofs/Facts.antt`.
2. **"No legal drop" gives `loss` in `best_drop`.** It starts from `loss` and takes the better of
   that and each legal drop. On a board with an empty cell there is always a legal drop, so the
   starting `loss` never decides anything, but that fact is argued here in words, not proved.
3. **Only the player who moved last is tested for four in a row.** That is how the game goes: a
   player can complete a line only by their own drop, and the game stops there. On a board that
   could not come up in a game (both players with four, or the player to move with four), the
   definition still gives an answer, and it means nothing.
4. **Boards that could not come up in a game are not ruled out.** A `Board` is any list of piles,
   so it can have a pile higher than `height`. The game only ever uses boards reached from `empty`
   by legal drops, where that cannot happen. A stricter file would carry a "well-formed" condition;
   it would be longer.
5. **The width is the board's number of columns, and the height is a separate number** that most
   definitions take as an argument. That is uneven. It is so because a pile's length says how full
   a column is but not how high it may grow.
6. **`has_four` looks for a line from each cell of the board.** The comment on it claims that every
   line of four cells on the board is one of the four lines "of" some cell on the board. For the
   first three kinds the line starts at that cell. For the fourth (up and to the left) the cell
   named is the corner below the line's top and left of its bottom, which is on the board whenever
   the line is. Lines that run off the board do no harm, because a cell off the board holds nothing.
7. **Four in a row means four or more.** Five in a line contain four, so they count. The line's
   length is fixed at four; it is not a parameter.
8. **The exit status.** 0, 1, 2 for loss, draw, win of the first player is my choice. With it, a
   program that does nothing (status 0) makes a false claim on both the 4×4 and the 7×6 board.

# Closest earlier work

Checked on 21 December 2026: the web, Hacker News, about 50 searches of GitHub, and about 150 searches
of the Rattle repositories made since its release on 17 December. A search can't prove that nothing
exists. If you know of something closer, please open an issue.

| Work | What it shows | About what |
|---|---|---|
| Allen (1988) and Allis (1988) | the first player wins 7×6 | solved by rules and strategies; not machine-checked |
| Tromp; Böck ([arXiv 2507.05267](https://arxiv.org/abs/2507.05267)); Takizawa ([arXiv 2411.01029](https://arxiv.org/abs/2411.01029)) | 7×6 solved by computer | not machine-checked |
| wugang6812, Lean 4: [narrow-connect-four](https://github.com/wugang6812/narrow-connect-four), [five-column](https://github.com/wugang6812/five-column-connect-four), [six-column](https://github.com/wugang6812/six-column-connect-four) | the outcomes for up to 6 columns, at every height | a model of the rules, with Lean's standard axioms. Its notes mention a separate proof for the standard 7×6 board; I found no public copy |
| Hurd, *Formal Verification of Chess Endgame Databases* (2005) | four-piece pawnless chess endgames follow from the rules | a model, in HOL4 |
| Wilding (1993) | a Nim program plays a winning strategy, proved down to the machine | an executable, for a much smaller game |
| Nipkow, [Alpha-Beta Pruning](https://www.isa-afp.org/entries/Alpha_Beta_Pruning.html) (2024) | alpha-beta search and its variants are correct | the algorithms, not a game's value |

So this is **not** claimed as the first formal proof that the first player wins 7×6, nor as the first
verified game solver. What I believe is new: the proof is about the executable itself. It says that
this x86-64 program returns the value of the empty 7×6 board, with no axiom, under Rattle's documented
assumptions.

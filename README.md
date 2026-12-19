# Maze Shortest Path — frontier-set level BFS

[![make.fun bounty](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounties/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=badge&utm_campaign=maze-shortest-20261220)
[![make.fun rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Luis-00004/maze-shortest-20261220/rank.svg)](https://make.fun/bounties/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=badge&utm_campaign=maze-shortest-20261220)
[![make.fun reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/Luis-00004/maze-shortest-20261220/reward.svg)](https://make.fun/bounties/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447?utm_source=github&utm_medium=badge&utm_campaign=maze-shortest-20261220)

Fastest-Python entry for the make.fun maze shortest-path bounty
(`u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447`).

## Governing spec values

- Entry point: `main.py` at the repo root, Python 3.13, standard
  library only, run as `python3 -P -s main.py` with the working
  directory outside the repo.
- Input: the single file `/input/<id>.in`; output: `/output/<id>.out`
  (an optional `argv` input/output pair is accepted for local testing;
  the default is exactly the paths above).
- Input holds 1+ mazes separated by exactly one blank line, LF line
  endings, no count line; each maze is an `R x C` grid over
  `# . S E` with exactly one `S` and one `E`. Maze sizes may differ
  within one file.
- Movement is 4-directional, never through `#`, never outside the
  grid, never wrapping around an edge.
- Output: one line per maze, in order — the shortest `S -> E` move
  count as a plain decimal integer, or `-1` if unreachable.
- Limits: each maze at most 2000x2000 and at most 400,000 cells; one
  test at most ~320,000 cells total; 1.9 s cap per test including
  Python startup; repo at most 1 MiB.
- Ranking: pass all hidden tests, then lowest total CPU.

## Method

Frontier-set level BFS: the frontier is the set of cells at exactly
one BFS level, expanded level by level; the distance is the level
counter, and the search stops the moment `E` is first seen from the
current level (distance = level + 1). No distance array, no heap, no
second search front.

- The frontier is stored as a flat list of cell indices in two
  reusable buffers rather than a Python `set`. Visited cells are
  overwritten with `#` at enqueue time, so a cell can never be
  enqueued twice — the list holds each frontier cell exactly once,
  i.e. it *is* the level set, without hashing overhead. `bench.py`
  times the literal-set variant on a subset: it is 1.35–1.51x slower
  on every family tried (open-sparse, lattice, random-25%,
  perfect maze, serpentine).
- The grid stays as flat bytes with stride `C + 1`. A C-level
  `bytes.translate` turns each row-terminating newline into `#`, and
  one padding row of `#` is added above and below, so the grid is
  fully walled around its border: left of column 0, right of column
  `C - 1`, and beyond the first/last row are all `#`. Neighbour
  checks need no bounds tests and can never wrap to another row —
  including 1-row and 1-column mazes and edge/wrap traps.
- Visited marking overwrites the cell byte with `#` in the same
  `bytearray`; there is no separate visited/distance structure.
- Single-cell levels (long corridors / serpentines, where the level
  count reaches six figures) take a fast path that skips iterator
  setup; it is the same level expansion with a one-cell frontier.
- One exact shortcut inside level-BFS semantics: a maze containing
  no `#` at all (C-level `in` scan, which stops at the first wall)
  has shortest path equal to the Manhattan distance.

## Correctness

`verify.py` compares the candidate maze-by-maze, exactly, against an
independent reference written a different way (deque of `(row, col)`
tuples, dict of distances, explicit bounds checks). Families:
public examples, exhaustive tiny shapes (1x2 … 3x2, every S/E
placement and wall subset), 1xN/Nx1, open grids, random walls at
1/12/25/37/55/70%, thousands of small random mazes, perfect mazes,
serpentines, lattice pillars, full-wall/diagonal/staircase/closed-
rectangle/cup no-path structures, rooms with doors, wrap traps, and
mixed-size batches.

Result (local Python 3.12.3): **7,124 mazes checked, all exact**,
including the public examples `ex1` = `2,-1,6`, `ex2` =
`1,1,2,-1,3,-1,-1,-1,29,12,3,7,9,5,1814,1145`, and practice =
`-1,37,-1,5170,521,1341`.

```
python3 verify.py [examples_dir]
```

## Benchmark

`bench.py` is a fixed-seed kill-test against a reference-style
baseline reconstructed from the kit description (plain deque BFS from
`S`, rows joined into one string, deque of flat cell numbers plus a
list of distances, stop when `E` leaves the queue). Each family is
one input file of ~160k–320k cells mirroring the hidden-test mix;
parsing is included on both sides; median of 5 runs, local
Python 3.12.3. Answers matched the baseline on every family.

| family | cells | candidate s | baseline s | ratio |
|---|---:|---:|---:|---:|
| public practice file | 275,502 | 0.1135 | 0.2041 | 0.556 |
| public ex2 edges | 3,308 | 0.0001 | 0.0027 | 0.038 |
| public ex1 brief | 65 | 0.0000 | 0.0000 | 0.977 |
| open, no walls 560x560 | 313,600 | 0.0003 | 0.3694 | 0.001 |
| open sparse 1.5% 560x560 | 313,600 | 0.2065 | 0.3606 | 0.573 |
| lattice pillar 501x501 | 251,001 | 0.1312 | 0.2406 | 0.545 |
| rooms with doors 480x480 | 230,400 | 0.1468 | 0.2574 | 0.570 |
| random 12% 450x450 | 202,500 | 0.1219 | 0.2198 | 0.555 |
| random 25% 450x450 | 202,500 | 0.1028 | 0.2008 | 0.512 |
| random 37% 450x450 | 202,500 | 0.0903 | 0.1626 | 0.555 |
| random 55% dense 450x450 | 202,500 | 0.0006 | 0.0012 | 0.485 |
| perfect maze 551x551 | 303,601 | 0.0542 | 0.0849 | 0.638 |
| serpentine 400x800 | 320,000 | 0.1697 | 0.2192 | 0.774 |
| no-path wall 500x500 | 250,000 | 0.0660 | 0.1228 | 0.538 |
| mixed 15 mazes | 268,853 | 0.0460 | 0.1834 | 0.251 |
| **total (sum of medians)** | | **1.2498** | **2.6296** | **0.475** |

Honest notes: the ex1 row is microseconds on both sides (ratio is
noise); the random-55% maze's reachable component from `S` is tiny,
so both sides sit near the parse floor; the open-no-wall row is the
Manhattan shortcut. Excluding that one row, the total ratio is still
0.553. The weakest large family is the serpentine at 0.774 — no
family loses.

End-to-end process timing on the public practice file
(`python3 -P -s main.py <practice.in> <out>`, median of 5):
0.162 s real, vs the 1.9 s per-test cap. A near-empty input (ex1)
takes 0.047 s real end-to-end, which bounds startup + I/O locally.

```
python3 bench.py [examples_dir] [repeats]
```

## License

MIT — see `LICENSE`.

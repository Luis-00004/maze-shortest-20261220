#!/usr/bin/env python3
"""Fixed-seed speed kill-test: candidate vs reference-style baseline.

Baseline is reconstructed from the kit description of the reference:
plain deque BFS from S, rows joined into one string, deque of flat
cell numbers plus a list of distances, stop when E leaves the queue.

Corpus families mirror the hidden-test mix (open, sparse, lattice,
rooms, random walls at several densities, perfect maze, serpentine,
no-path, many-small mixed), each family one input file of roughly
160k-320k cells.  Median of N runs per side; parsing included both
sides.  A literal frontier-``set`` variant is timed on a subset to
justify the list-of-level-set representation in main.py.

Usage: python3 bench.py [examples_dir] [repeats]
"""

import os
import random
import statistics
import sys
import time
from collections import deque
from pathlib import Path

import main as candidate

_NL_TO_WALL = bytes.maketrans(b"\n", b"#")


# ---------- baseline: reference-style deque + distance list ----------
def baseline_one(m):
    rows = m.decode().splitlines()
    R, C = len(rows), len(rows[0])
    grid = "".join(rows)
    s = grid.find("S")
    e = grid.find("E")
    dist = [-1] * (R * C)
    dist[s] = 0
    q = deque([s])
    while q:
        cell = q.popleft()
        d = dist[cell]
        if cell == e:
            return d
        r, c = divmod(cell, C)
        nd = d + 1
        if r > 0:
            nb = cell - C
            if dist[nb] < 0 and grid[nb] != "#":
                dist[nb] = nd
                q.append(nb)
        if r < R - 1:
            nb = cell + C
            if dist[nb] < 0 and grid[nb] != "#":
                dist[nb] = nd
                q.append(nb)
        if c > 0:
            nb = cell - 1
            if dist[nb] < 0 and grid[nb] != "#":
                dist[nb] = nd
                q.append(nb)
        if c < C - 1:
            nb = cell + 1
            if dist[nb] < 0 and grid[nb] != "#":
                dist[nb] = nd
                q.append(nb)
    return -1


def baseline_bytes(data):
    return [baseline_one(m) for m in data.split(b"\n\n") if m and m != b"\n"]


# ---------- variant: literal frontier set ----------
def set_variant_one(m):
    s = m.find(b"S")
    e = m.find(b"E")
    nl = m.find(b"\n")
    stride = (nl if nl != -1 else len(m)) + 1
    if b"#" not in m:
        sr, sc = divmod(s, stride)
        er, ec = divmod(e, stride)
        return abs(sr - er) + abs(sc - ec)
    if not m.endswith(b"\n"):
        m += b"\n"
    pad = b"#" * stride
    g = bytearray(pad + m.translate(_NL_TO_WALL) + pad)
    g[s + stride] = 35
    frontier = {s + stride}
    dist = 0
    w = stride
    while frontier:
        dist += 1
        nxt = set()
        add = nxt.add
        for cell in frontier:
            for nb in (cell - 1, cell + 1, cell - w, cell + w):
                v = g[nb]
                if v != 35:
                    if v == 69:
                        return dist
                    g[nb] = 35
                    add(nb)
        frontier = nxt
    return -1


def set_variant_bytes(data):
    return [set_variant_one(m) for m in data.split(b"\n\n")
            if m and m != b"\n"]


# ---------- corpus generation (fixed seed) ----------
def encode(mazes):
    return ("\n\n".join("\n".join(rows) for rows in mazes) + "\n").encode()


def with_se(grid, s=(0, 0), e=None, clear=0):
    R, C = len(grid), len(grid[0])
    if e is None:
        e = (R - 1, C - 1)
    for cr, cc in (s, e):
        for r in range(max(0, cr - clear), min(R, cr + clear + 1)):
            for c in range(max(0, cc - clear), min(C, cc + clear + 1)):
                grid[r][c] = "."
    grid[s[0]][s[1]] = "S"
    grid[e[0]][e[1]] = "E"
    return ["".join(row) for row in grid]


def random_grid(rng, R, C, density):
    return [["#" if rng.random() < density else "." for _ in range(C)]
            for _ in range(R)]


def perfect_maze(rng, R, C):
    grid = [["#"] * C for _ in range(R)]
    stack = [(1, 1)]
    grid[1][1] = "."
    while stack:
        r, c = stack[-1]
        nbrs = [(r + dr, c + dc) for dr, dc in
                ((-2, 0), (2, 0), (0, -2), (0, 2))
                if 0 < r + dr < R - 1 and 0 < c + dc < C - 1
                and grid[r + dr][c + dc] == "#"]
        if not nbrs:
            stack.pop()
            continue
        nr, nc = rng.choice(nbrs)
        grid[(r + nr) // 2][(c + nc) // 2] = "."
        grid[nr][nc] = "."
        stack.append((nr, nc))
    return with_se(grid, (1, 1), (R - 2, C - 2))


def serpentine(R, C):
    grid = [["."] * C for _ in range(R)]
    for r in range(1, R, 2):
        gap = C - 1 if (r // 2) % 2 == 0 else 0
        for c in range(C):
            if c != gap:
                grid[r][c] = "#"
    return with_se(grid, (0, 0),
                   (R - 1, C - 1 if (R // 2) % 2 == 1 else 0))


def build_corpus(rng):
    corpus = []

    def add(name, mazes):
        cells = sum(len(rows) * len(rows[0]) for rows in mazes)
        corpus.append((name, encode(mazes), cells))

    add("open_no_wall 560x560",
        [with_se([["."] * 560 for _ in range(560)])])
    add("open_sparse_1.5% 560x560",
        [with_se(random_grid(rng, 560, 560, 0.015))])
    add("lattice_pillar 501x501",
        [with_se([["#" if r % 2 == 0 and c % 2 == 0 and 0 < r < 500
                   and 0 < c < 500 else "." for c in range(501)]
                  for r in range(501)])])
    rooms = [["."] * 480 for _ in range(480)]
    for r in range(40, 479, 40):
        doors = {seg + rng.randint(1, 38) for seg in range(0, 480, 40)}
        for c in range(480):
            if c not in doors:
                rooms[r][c] = "#"
    for c in range(40, 479, 40):
        doors = {seg + rng.randint(1, 38) for seg in range(0, 480, 40)}
        for r in range(480):
            if r not in doors and r % 40 != 0:
                rooms[r][c] = "#"
    add("rooms_doors 480x480", [with_se(rooms)])
    for density in (0.12, 0.25, 0.37):
        add(f"random_{int(density * 100)}% 450x450",
            [with_se(random_grid(rng, 450, 450, density), clear=3)])
    add("random_55%_dense 450x450",
        [with_se(random_grid(rng, 450, 450, 0.55), clear=3)])
    add("perfect_maze 551x551", [perfect_maze(rng, 551, 551)])
    add("serpentine 400x800", [serpentine(400, 800)])
    nopath = random_grid(rng, 500, 500, 0.2)
    for r in range(500):
        nopath[r][250] = "#"
    add("no_path_wall 500x500", [with_se(nopath)])
    mixed = []
    for _ in range(15):
        R, C = rng.randint(60, 220), rng.randint(60, 220)
        mixed.append(with_se(random_grid(
            rng, R, C, rng.choice((0.0, 0.12, 0.25, 0.37))), clear=2))
    add("mixed_15_mazes", mixed)
    return corpus


def timed(fn, data, repeats):
    times = []
    result = None
    for _ in range(repeats):
        t0 = time.perf_counter()
        result = fn(data)
        times.append(time.perf_counter() - t0)
    return statistics.median(times), result


def main():
    examples_dir = sys.argv[1] if len(sys.argv) > 1 else None
    repeats = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    rng = random.Random(20261220)
    corpus = build_corpus(rng)
    if examples_dir:
        for in_file in sorted((Path(examples_dir) / "input").glob("*.in")):
            data = in_file.read_bytes()
            cells = sum(1 for b in data if b not in (10,))
            corpus.insert(0, (f"public:{in_file.name}", data, cells))

    print(f"{'family':34s} {'cells':>8s} {'cand_s':>9s} {'base_s':>9s} "
          f"{'ratio':>6s}  answers_match")
    tot_c = tot_b = 0.0
    worst = 0.0
    for name, data, cells in corpus:
        t_c, ans_c = timed(candidate.solve_bytes, data, repeats)
        t_b, ans_b = timed(baseline_bytes, data, repeats)
        match = ans_c == ans_b
        if not match:
            print("ANSWER MISMATCH", name, ans_c, ans_b)
            raise SystemExit(1)
        tot_c += t_c
        tot_b += t_b
        worst = max(worst, t_c / t_b if t_b else 0)
        print(f"{name:34s} {cells:8d} {t_c:9.4f} {t_b:9.4f} "
              f"{t_c / t_b:6.3f}  {match}  ans={ans_c[:4]}"
              f"{'...' if len(ans_c) > 4 else ''}")
    print(f"{'TOTAL (median sum)':34s} {'':8s} {tot_c:9.4f} {tot_b:9.4f} "
          f"{tot_c / tot_b:6.3f}")
    print(f"worst family ratio: {worst:.3f}")

    print("\nfrontier representation variant (subset, median s):")
    for name, data, cells in corpus:
        if any(k in name for k in ("open_sparse", "lattice", "perfect",
                                   "serpentine", "random_25")):
            t_list, _ = timed(candidate.solve_bytes, data, repeats)
            t_set, ans_s = timed(set_variant_bytes, data, repeats)
            assert ans_s == candidate.solve_bytes(data)
            print(f"  {name:34s} list={t_list:.4f} set={t_set:.4f} "
                  f"set/list={t_set / t_list:.3f}")

    here = Path(__file__).resolve().parent
    total = 0
    for fname in ("main.py", "verify.py", "bench.py", "README.md",
                  "LICENSE"):
        p = here / fname
        if p.exists():
            size = os.path.getsize(p)
            total += size
            print(f"size {fname}: {size} bytes")
    print(f"size total listed: {total} bytes")


if __name__ == "__main__":
    main()

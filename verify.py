#!/usr/bin/env python3
"""Adversarial correctness check: candidate vs an independent reference.

The reference is deliberately written a different way from main.py:
deque of (row, col) tuples, a dict of distances, explicit bounds
checks on a list-of-strings grid.  Every generated family below is
compared maze-by-maze, exactly, against the candidate's solve_bytes.

Usage: python3 verify.py [examples_dir]
  examples_dir, if given, is the kit examples folder containing
  input/*.in and reference/*.out; those public files are checked too.
"""

import itertools
import random
import sys
from collections import deque
from pathlib import Path

import main as candidate

CHECKS = 0


def ref_solve(rows):
    R, C = len(rows), len(rows[0])
    start = goal = None
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch == "S":
                start = (r, c)
            elif ch == "E":
                goal = (r, c)
    dist = {start: 0}
    q = deque([start])
    while q:
        r, c = q.popleft()
        d = dist[(r, c)]
        if (r, c) == goal:
            return d
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < R and 0 <= nc < C and rows[nr][nc] != "#" \
                    and (nr, nc) not in dist:
                dist[(nr, nc)] = d + 1
                q.append((nr, nc))
    return -1


def encode(mazes):
    return ("\n\n".join("\n".join(rows) for rows in mazes) + "\n").encode()


def check(mazes, label):
    global CHECKS
    expected = [ref_solve(rows) for rows in mazes]
    got = candidate.solve_bytes(encode(mazes))
    CHECKS += len(mazes)
    if got != expected:
        for rows, exp, act in zip(mazes, expected, got):
            if exp != act:
                print("MISMATCH", label, "expected", exp, "got", act)
                print("\n".join(rows))
                raise SystemExit(1)
        print("MISMATCH (length)", label, expected, got)
        raise SystemExit(1)


def place(grid, rng):
    """grid: list of list of chars with '#' walls and '.' free; add S/E."""
    free = [(r, c) for r, row in enumerate(grid)
            for c, ch in enumerate(row) if ch == "."]
    if len(free) < 2:
        return None
    (sr, sc), (er, ec) = rng.sample(free, 2)
    grid[sr][sc] = "S"
    grid[er][ec] = "E"
    return ["".join(row) for row in grid]


def random_maze(rng, R, C, density):
    grid = [["#" if rng.random() < density else "." for _ in range(C)]
            for _ in range(R)]
    return place(grid, rng)


def perfect_maze(rng, R, C):
    # R, C odd; iterative DFS carving on the odd lattice.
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
    grid[1][1] = "S"
    grid[R - 2][C - 2] = "E"
    return ["".join(row) for row in grid]


def serpentine(R, C):
    grid = [["."] * C for _ in range(R)]
    for r in range(1, R, 2):
        gap = C - 1 if (r // 2) % 2 == 0 else 0
        for c in range(C):
            if c != gap:
                grid[r][c] = "#"
    grid[0][0] = "S"
    grid[R - 1][C - 1 if (R // 2) % 2 == 1 else 0] = "E"
    return ["".join(row) for row in grid]


def main():
    global CHECKS
    rng = random.Random(20261220)

    # --- public examples (optional dir argument) ---
    if len(sys.argv) > 1:
        ex = Path(sys.argv[1])
        for in_file in sorted((ex / "input").glob("*.in")):
            data = in_file.read_bytes()
            expected = [int(x) for x in
                        (ex / "reference" / (in_file.stem + ".out"))
                        .read_text().split()]
            got = candidate.solve_bytes(data)
            CHECKS += len(expected)
            status = "OK" if got == expected else "MISMATCH"
            print(f"example {in_file.name}: {len(expected)} mazes {status} "
                  f"answers={got}")
            if got != expected:
                print("expected", expected)
                raise SystemExit(1)

    # --- exhaustive tiny shapes ---
    for R, C in ((1, 2), (2, 1), (1, 3), (3, 1), (2, 2), (1, 4), (4, 1),
                 (2, 3), (3, 2)):
        cells = [(r, c) for r in range(R) for c in range(C)]
        mazes = []
        for s, e in itertools.permutations(cells, 2):
            others = [p for p in cells if p not in (s, e)]
            for mask in range(1 << len(others)):
                grid = [["."] * C for _ in range(R)]
                for i, (r, c) in enumerate(others):
                    if mask >> i & 1:
                        grid[r][c] = "#"
                grid[s[0]][s[1]] = "S"
                grid[e[0]][e[1]] = "E"
                mazes.append(["".join(row) for row in grid])
        check(mazes, f"exhaustive {R}x{C}")
    print("exhaustive tiny shapes OK, checks so far", CHECKS)

    # --- 1xN / Nx1 with walls, every S/E placement sampled ---
    mazes = []
    for _ in range(300):
        n = rng.randint(2, 60)
        row = ["#" if rng.random() < 0.3 else "." for _ in range(n)]
        m = place([row[:]], rng)
        if m:
            mazes.append(m)
            mazes.append([ch for ch in m[0]])  # transposed Nx1
    check(mazes, "1xN/Nx1")
    print("1xN/Nx1 OK, checks so far", CHECKS)

    # --- open (no walls) incl. edges/corners ---
    mazes = []
    for R, C in ((1, 2), (2, 2), (3, 7), (40, 40), (1, 500), (500, 1),
                 (200, 3)):
        for s, e in (((0, 0), (R - 1, C - 1)), ((0, C - 1), (R - 1, 0)),
                     ((0, 0), (0, C - 1)), ((R - 1, 0), (0, 0))):
            if s == e:
                continue
            grid = [["."] * C for _ in range(R)]
            grid[s[0]][s[1]] = "S"
            grid[e[0]][e[1]] = "E"
            mazes.append(["".join(row) for row in grid])
    check(mazes, "open")
    print("open OK, checks so far", CHECKS)

    # --- random densities, many sizes, batched ---
    for density in (0.01, 0.12, 0.25, 0.37, 0.55, 0.7):
        mazes = []
        for _ in range(220):
            R, C = rng.randint(1, 45), rng.randint(1, 45)
            if R * C < 2:
                continue
            m = random_maze(rng, R, C, density)
            if m:
                mazes.append(m)
        check(mazes, f"random {density}")
    print("random densities OK, checks so far", CHECKS)

    # --- thousands of small random mazes ---
    for chunk in range(10):
        mazes = []
        for _ in range(400):
            R, C = rng.randint(1, 12), rng.randint(1, 12)
            if R * C < 2:
                continue
            m = random_maze(rng, R, C, rng.choice((0.0, 0.2, 0.37, 0.5)))
            if m:
                mazes.append(m)
        check(mazes, f"small random chunk {chunk}")
    print("small random OK, checks so far", CHECKS)

    # --- perfect mazes + serpentines ---
    mazes = [perfect_maze(rng, R, C)
             for R, C in ((11, 11), (31, 51), (101, 101), (201, 151),
                          (51, 401), (401, 51))]
    mazes += [serpentine(R, C) for R, C in
              ((5, 10), (21, 30), (101, 80), (41, 400), (400, 41))]
    check(mazes, "perfect/serpentine")
    print("perfect/serpentine OK, checks so far", CHECKS)

    # --- lattice pillars (many equal shortest paths) ---
    mazes = []
    for R, C in ((21, 21), (61, 41), (100, 100)):
        grid = [["#" if r % 2 == 0 and c % 2 == 0 and 0 < r < R - 1
                 and 0 < c < C - 1 else "." for c in range(C)]
                for r in range(R)]
        grid[0][0] = "S"
        grid[R - 1][C - 1] = "E"
        mazes.append(["".join(row) for row in grid])
    check(mazes, "lattice")
    print("lattice OK, checks so far", CHECKS)

    # --- structured no-path / one-gap families ---
    mazes = []
    for R, C in ((20, 30), (51, 51), (7, 90)):
        # full vertical wall, no gap / one gap
        for gap in (None, 0, R // 2, R - 1):
            grid = [["."] * C for _ in range(R)]
            for r in range(R):
                if r != gap:
                    grid[r][C // 2] = "#"
            grid[0][0] = "S"
            grid[R - 1][C - 1] = "E"
            mazes.append(["".join(row) for row in grid])
        # full horizontal wall, no gap / one gap
        for gap in (None, 0, C // 2, C - 1):
            grid = [["."] * C for _ in range(R)]
            for c in range(C):
                if c != gap:
                    grid[R // 2][c] = "#"
            grid[0][0] = "S"
            grid[R - 1][C - 1] = "E"
            mazes.append(["".join(row) for row in grid])
        # diagonal wall (touching corners block 4-dir movement)
        n = min(R, C)
        grid = [["."] * C for _ in range(R)]
        for i in range(n):
            grid[i][i] = "#"
        grid[0][C - 1] = "S"
        grid[R - 1][0] = "E"
        mazes.append(["".join(row) for row in grid])
        # staircase wall
        grid = [["."] * C for _ in range(R)]
        r = c = 0
        while r < R and c < C:
            grid[r][c] = "#"
            if c + 1 < C:
                grid[r][c + 1] = "#"
            r += 1
            c += 1
        grid[0][C - 1] = "S"
        grid[R - 1][0] = "E"
        mazes.append(["".join(row) for row in grid])
        # closed rectangle around E, 0 / 1 door
        for door in (False, True):
            grid = [["."] * C for _ in range(R)]
            r0, r1, c0, c1 = R // 4, 3 * R // 4, C // 4, 3 * C // 4
            for c in range(c0, c1 + 1):
                grid[r0][c] = grid[r1][c] = "#"
            for r in range(r0, r1 + 1):
                grid[r][c0] = grid[r][c1] = "#"
            if door:
                grid[r0][(c0 + c1) // 2] = "."
            grid[0][0] = "S"
            grid[(r0 + r1) // 2][(c0 + c1) // 2] = "E"
            mazes.append(["".join(row) for row in grid])
        # cup around S (S boxed except one opening / fully boxed)
        for opening in (False, True):
            grid = [["."] * C for _ in range(R)]
            sr, sc = R // 2, C // 2
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                grid[sr + dr][sc + dc] = "#"
            if opening:
                grid[sr - 1][sc] = "."
            grid[sr][sc] = "S"
            grid[0][0] = "E"
            mazes.append(["".join(row) for row in grid])
    check(mazes, "structured no-path")
    print("structured no-path OK, checks so far", CHECKS)

    # --- rooms with doors ---
    mazes = []
    for R, C, step in ((61, 61, 15), (90, 70, 22)):
        grid = [["."] * C for _ in range(R)]
        for r in range(step, R - 1, step):
            door = rng.randrange(C)
            for c in range(C):
                if c != door:
                    grid[r][c] = "#"
        for c in range(step, C - 1, step):
            door = rng.randrange(R)
            for r in range(R):
                if r != door:
                    grid[r][c] = "#"
        grid[0][0] = "S"
        grid[R - 1][C - 1] = "E"
        mazes.append(["".join(row) for row in grid])
    check(mazes, "rooms")
    print("rooms OK, checks so far", CHECKS)

    # --- wrap traps: S/E at row edges, only "path" would wrap ---
    mazes = [
        ["..S", "E.."],          # wrap right->next row left would be 1
        ["S..", "..E"],
        ["#S", "E#"],
        ["S#", "#E"],
        ["...S", "E..."],
        ["S...", "...E"],
        ["..#S", "E#.."],
        ["S", ".", "#", "E"],
        ["SE"],
        ["ES"],
        ["S", "E"],
        ["E", "S"],
        ["S.E"],
        ["S#E"],
    ]
    check(mazes, "wrap traps")
    print("wrap traps OK, checks so far", CHECKS)

    # --- mixed-size batch in one file (spec: sizes may differ) ---
    mazes = []
    for _ in range(60):
        R, C = rng.randint(1, 80), rng.randint(1, 80)
        if R * C < 2:
            continue
        m = random_maze(rng, R, C, rng.choice((0.0, 0.12, 0.37, 0.55)))
        if m:
            mazes.append(m)
    mazes.append(perfect_maze(rng, 81, 81))
    mazes.append(serpentine(31, 120))
    check(mazes, "mixed batch")
    print("mixed batch OK, checks so far", CHECKS)

    print(f"ALL OK: {CHECKS} mazes checked exact vs independent reference")


if __name__ == "__main__":
    main()

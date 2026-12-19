#!/usr/bin/env python3
"""Maze shortest path: frontier-set level BFS.

The frontier is the set of cells at exactly one BFS level.  It is stored
as a flat list of cell indices (two reusable buffers) rather than a
Python ``set``: visited cells are overwritten with ``#`` at enqueue
time, so a cell can never be enqueued twice and the list therefore
holds each frontier cell exactly once -- it *is* the level set, without
hashing overhead.  (bench.py times the literal-set variant; it loses.)

Grid representation: the raw maze bytes are kept flat with stride
``C + 1``.  A C-level ``bytes.translate`` turns every row-terminating
newline into ``#``, and one padding row of ``#`` is added above and
below, so the grid is fully walled around its border: the left
neighbour of column 0 and the right neighbour of column ``C - 1`` are
``#``, as are the neighbours beyond the first/last row.  Neighbour
checks therefore need no bounds tests and can never wrap to another
row.  Visited marking overwrites the cell byte with ``#`` in the same
bytearray, so there is no separate visited/distance structure; the
distance is the level counter, and the search stops the moment ``E``
is first seen from the current level (distance = level + 1).

One exact shortcut, still inside level-BFS semantics: a maze with no
``#`` at all (checked with a C-level ``in`` scan that stops at the
first wall) has shortest path equal to the Manhattan distance.
"""

import os
import sys

_NL_TO_WALL = bytes.maketrans(b"\n", b"#")
_WALL = 35  # ord('#')
_GOAL = 69  # ord('E')


def _solve_one(m):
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
    g[s + stride] = _WALL

    frontier = [s + stride]
    nxt = []
    dist = 0
    w = stride
    wall = _WALL
    goal = _GOAL
    while frontier:
        # Single-cell levels (long corridors) skip the iterator setup;
        # this is the same level expansion with a one-cell frontier.
        while len(frontier) == 1:
            cell = frontier[0]
            dist += 1
            nxt.clear()
            append = nxt.append
            nb = cell - 1
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell + 1
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell - w
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell + w
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            frontier, nxt = nxt, frontier
        if not frontier:
            break
        dist += 1
        nxt.clear()
        append = nxt.append
        for cell in frontier:
            nb = cell - 1
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell + 1
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell - w
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
            nb = cell + w
            v = g[nb]
            if v != wall:
                if v == goal:
                    return dist
                g[nb] = wall
                append(nb)
        frontier, nxt = nxt, frontier
    return -1


def solve_bytes(data):
    return [_solve_one(m) for m in data.split(b"\n\n") if m and m != b"\n"]


def main():
    argv = sys.argv
    if len(argv) > 2:
        in_path, out_path = argv[1], argv[2]
    else:
        name = next(n for n in os.listdir("/input") if n.endswith(".in"))
        in_path = "/input/" + name
        out_path = "/output/" + name[:-3] + ".out"
    with open(in_path, "rb") as f:
        data = f.read()
    answers = solve_bytes(data)
    with open(out_path, "wb") as f:
        f.write(("\n".join(map(str, answers)) + "\n").encode())


if __name__ == "__main__":
    main()

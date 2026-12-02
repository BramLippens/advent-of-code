"""Helpers that come up in almost every Advent of Code year."""

from __future__ import annotations

import heapq
import itertools
import math
import re
from collections import Counter, defaultdict, deque
from functools import cache, reduce

__all__ = [
    "Counter", "defaultdict", "deque", "cache", "reduce", "heapq", "itertools", "math", "re",
    "ints", "pos_ints", "lines", "blocks", "grid", "find", "DIRS4", "DIRS8",
    "neighbours4", "neighbours8", "in_bounds", "manhattan", "dijkstra", "bfs",
]


def ints(text: str) -> list[int]:
    """All integers in a string, including negative ones."""
    return [int(x) for x in re.findall(r"-?\d+", text)]


def pos_ints(text: str) -> list[int]:
    """All integers, ignoring minus signs (for inputs like '3-7' ranges)."""
    return [int(x) for x in re.findall(r"\d+", text)]


def lines(data: str) -> list[str]:
    return data.strip("\n").splitlines()


def blocks(data: str) -> list[str]:
    """Split input on blank lines."""
    return data.strip("\n").split("\n\n")


def grid(data: str) -> dict[complex, str]:
    """Grid as {complex(x, y): char}; x goes right, y goes down. 1j is one step down."""
    return {
        complex(x, y): ch
        for y, row in enumerate(lines(data))
        for x, ch in enumerate(row)
    }


def find(g: dict[complex, str], ch: str) -> complex:
    return next(p for p, c in g.items() if c == ch)


DIRS4 = (1, 1j, -1, -1j)  # right, down, left, up
DIRS8 = DIRS4 + (1 + 1j, 1 - 1j, -1 + 1j, -1 - 1j)


def neighbours4(p: complex):
    return (p + d for d in DIRS4)


def neighbours8(p: complex):
    return (p + d for d in DIRS8)


def in_bounds(p: complex, width: int, height: int) -> bool:
    return 0 <= p.real < width and 0 <= p.imag < height


def manhattan(a: complex, b: complex = 0) -> int:
    d = a - b
    return int(abs(d.real) + abs(d.imag))


def bfs(start, neighbours):
    """Distance to every reachable state. `neighbours(state)` yields next states."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for nxt in neighbours(cur):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                queue.append(nxt)
    return dist


def dijkstra(start, neighbours, goal=None):
    """Shortest costs. `neighbours(state)` yields (next_state, cost).
    `goal` may be a state or a predicate; if given, returns the cost to reach it."""
    is_goal = goal if callable(goal) else (lambda s: s == goal)
    dist = {start: 0}
    heap = [(0, next(_counter), start)]
    while heap:
        d, _, cur = heapq.heappop(heap)
        if d > dist[cur]:
            continue
        if goal is not None and is_goal(cur):
            return d
        for nxt, cost in neighbours(cur):
            nd = d + cost
            if nd < dist.get(nxt, math.inf):
                dist[nxt] = nd
                heapq.heappush(heap, (nd, next(_counter), nxt))
    return None if goal is not None else dist


_counter = itertools.count()  # tie-breaker so states never get compared in the heap

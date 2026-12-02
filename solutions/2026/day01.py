"""Advent of Code 2026 - Day 1
https://adventofcode.com/2026/day/1

Run:  ./aoc.sh run 2026 1        (real input, downloaded automatically)
      ./aoc.sh run 2026 1 -e     (the EXAMPLE below, checked against EXAMPLE_ANSWERS)
"""

from aoc.utils import *  # noqa: F401,F403  (ints, grid, neighbours, ...)

EXAMPLE = """\
57
57
55
57
76
78
57
45
43
78
43
76
43
78
57
45
57
76
43
43
76
"""
EXAMPLE_ANSWERS = (None, None)  # fill in from the puzzle text, e.g. (142, 281)


def parse(data: str):
    return data.strip().splitlines()


def part1(data: str):
    lines = parse(data)
    from collections import Counter
    counts = Counter(lines)

    top_3_by_count = sorted(counts.items(), key=lambda pair: pair[1], reverse=True)[:3]
    result  = math.prod(int(key) for key, _ in top_3_by_count)
    return result


def part2(data: str):
    lines = parse(data)
    from collections import Counter
    counts = Counter(lines)

    top_3_by_count = sorted(counts.items(), key=lambda pair: pair[1], reverse=False)[:3]
    result  = math.prod(int(key) for key, _ in top_3_by_count)
    return result

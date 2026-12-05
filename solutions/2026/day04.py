"""Advent of Code 2026 - Day 4
https://adventofcode.com/2026/day/4

Run:  ./aoc.sh run 2026 4        (real input, downloaded automatically)
      ./aoc.sh run 2026 4 -e     (the EXAMPLE below, checked against EXAMPLE_ANSWERS)
"""

from aoc.utils import *  # noqa: F401,F403  (ints, grid, neighbours, ...)
import itertools

EXAMPLE = """\
rgbrgbrgbr
?rv
o??v???y
??bg?v??
??b?????
???
"""
EXAMPLE_ANSWERS = (None, None)  # fill in from the puzzle text, e.g. (142, 281)
EXAMPLE2 = """\
rro??
?g
?g???
??r?????
??g?
??
yy?v?o
???v
b?g??
?y??v?or
????r?o
??
?????
?r??v?r
"""

def parse(data: str):
    return data.strip().splitlines()

def min_instructions(line: str) -> int:
    n = len(line)
    for length in range(1, n + 1):
        valid = True
        for offset in range(length):
            # Collect all known (non-'?') characters at positions offset, offset+length, ...
            known = {line[i] for i in range(offset, n, length) if line[i] != "?"}
            # If two different known colors land on the same repeating slot, this length fails
            if len(known) > 1:
                valid = False
                break
        if valid:
            return length
    return n


def part1(data: str) -> int:
    lines = parse(data)
    return sum(min_instructions(line) for line in lines)


def part2(data: str):
    lines = parse(data)
    line = ''.join(lines)
    return  min_instructions(line)

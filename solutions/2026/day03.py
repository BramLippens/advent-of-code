"""Advent of Code 2026 - Day 3
https://adventofcode.com/2026/day/3

Run:  ./aoc.sh run 2026 3        (real input, downloaded automatically)
      ./aoc.sh run 2026 3 -e     (the EXAMPLE below, checked against EXAMPLE_ANSWERS)
"""

from aoc.utils import *  # noqa: F401,F403  (ints, grid, neighbours, ...)

EXAMPLE = """\
#####
#####
#####
#####
#####
"""
EXAMPLE_ANSWERS = (None, None)  # fill in from the puzzle text, e.g. (142, 281)


def parse(data: str):
    return data.strip().splitlines()


def part1(data: str):
    x, y = 0,0
    lines = parse(data)
    total = 0

    for line in lines:
        x = 0
        for point in line:
            if point == '#':
                counter = 0
                while counter + 1 + y < len(lines) and counter + 1 + x < len(lines[0]):
                    counter += 1
                    if lines[y+counter][x] == '#' and lines[y][x+counter] == '#' and lines[y+counter][x+counter] == '#':
                        total += 1
            x += 1
        y += 1


    return total


def _check(start_coords, grid):
    return

def part2(data: str):
    lines = parse(data)

    trees = set()
    for y, line in enumerate(lines):
        for x, ch in enumerate(line):
            if ch == '#':
                trees.add((x, y))

    count = 0
    for p in trees:
        for q in trees:
            dx = q[0] - p[0]
            dy = q[1] - p[1]
            if not (dx > 0 and dy >= 0):
                continue
            corner3 = (p[0] - dy, p[1] + dx)
            corner4 = (q[0] - dy, q[1] + dx)

            if corner3 in trees and corner4 in trees:
                count += 1

    return count

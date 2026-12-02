"""Advent of Code 2026 - Day 2
https://adventofcode.com/2026/day/2

Run:  ./aoc.sh run 2026 2        (real input, downloaded automatically)
      ./aoc.sh run 2026 2 -e     (the EXAMPLE below, checked against EXAMPLE_ANSWERS)
"""

from aoc.utils import *  # noqa: F401,F403  (ints, grid, neighbours, ...)

EXAMPLE = """\
vrvbvg
"""
EXAMPLE_ANSWERS = (None, None)  # fill in from the puzzle text, e.g. (142, 281)

WAYPOINTS = ['r','o','y','g','b','v']
BETTER_WAYPOINTS = ['r','v','b','g','y','o']

def parse(data: str):
    return data.strip().splitlines()

def _calculate_distance(program):
    distance = 0
    last_index = 0
    for command in program:
        index = WAYPOINTS.index(command)
        if index <= last_index:
            distance += len(WAYPOINTS) - last_index + index
        else:
            distance += index - last_index
        
        last_index = index
    return distance

def part1(data: str):
    program = parse(data)[0]
    return _calculate_distance(program)


def part2(data: str):
    program = parse(data)[0]
    better_program = ''
    for waypoint in BETTER_WAYPOINTS:
        better_program += waypoint * program.count(waypoint)

    return _calculate_distance(better_program)

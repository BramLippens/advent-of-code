#!/usr/bin/env bash
# Launcher: ./aoc run 2026 1   (works from any directory)
cd "$(dirname "$(readlink -f "$0")")" && exec python3 -m aoc "$@"

# Advent of Code 2022–2026

Python 3, standard library only. Every puzzle already has a file:
`solutions/<year>/dayNN.py` (25 days for 2022–2024, 12 days from 2025 on).

## One-time setup
1. Log in at https://adventofcode.com.
2. Open the browser dev tools → Storage/Application → Cookies → copy the value of `session`.
3. Save it: `echo 'PASTE_HERE' > .session` (this file is git-ignored).

## Daily loop
```bash
./aoc.sh run -e             # today's puzzle against the EXAMPLE in the file
./aoc.sh run                # today's puzzle against your real input (downloaded once)
./aoc.sh submit 2026 1 1    # submit part 1 (runs your code to get the answer)
```
Other puzzles: give year and day, e.g. `./aoc.sh run 2023 5`, or just a day: `./aoc.sh run 5`.

| Command | What it does |
|---|---|
| `run [YEAR] [DAY] [-e] [-p 1\|2]` | Run part 1 and 2 (or one), with timing. `-e` uses `EXAMPLE` and checks `EXAMPLE_ANSWERS`. |
| `fetch [YEAR] [DAY] [-f]` | Download the input to `inputs/` (`-f` re-downloads). |
| `submit YEAR DAY PART [ANSWER]` | Submit an answer; without ANSWER it runs your solution. |
| `new [YEAR] [DAY]` | Recreate a solution file from `aoc/template.py`. |
| `status` | Overview of which days you've started. |

## Writing a solution
Each file has `EXAMPLE`, `EXAMPLE_ANSWERS`, `parse`, `part1` and `part2`. Paste the
example from the puzzle text into `EXAMPLE`; if part 2 has a different example, add
`EXAMPLE2 = """..."""`. `part1`/`part2` get the raw input string and return the answer.

`aoc/utils.py` is imported into every file: `ints`, `blocks`, `lines`, `grid`
(dict of complex coordinates), `DIRS4`/`DIRS8`, `neighbours4/8`, `manhattan`,
`bfs`, `dijkstra`, plus `Counter`, `defaultdict`, `deque`, `cache`, `re`, `math`, `itertools`, `heapq`.

## Notes
- Inputs are git-ignored: Advent of Code asks people not to publish them.
- Inputs are downloaded once and cached; the tool refuses to fetch before a puzzle unlocks
  (midnight US Eastern = 06:00 CET).
- Set `AOC_USER_AGENT` to add your contact info to requests, as the AoC creator asks of tools.

## Web editor (AoC Workbench)
`web/` is a small Flask app: puzzle text on the left, a code editor on the right,
buttons to run on the example or real input, submit, and commit + push a day.
It works on the same files as `./aoc.sh`, and runs solutions through it.

- Locally: `python -m venv .venv && .venv/bin/pip install flask && .venv/bin/python -m web.app`
  then open http://127.0.0.1:8890
- Docker: `docker build -f web/Dockerfile -t aoc-workbench .` and mount this folder at `/repo`
  (runs on port 8000). Set `RUN_TIMEOUT` (seconds, default 120) or `GIT_PUSH=0` if you like.
- Shortcuts: Ctrl+S save, Ctrl+Enter run example, Ctrl+Shift+Enter run real input,
  Alt+←/→ previous/next day. Hover an example block in the puzzle → "→ EXAMPLE".
- Puzzle text is cached in `puzzles/` (git-ignored); press ↻ Refresh after earning a star.

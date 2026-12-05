"""Command line for running Advent of Code solutions.

Usage (from the project root):
    ./aoc.sh run [YEAR] [DAY] [-e] [-p 1|2]   run a solution (default: today's puzzle)
    ./aoc.sh fetch [YEAR] [DAY]               download the puzzle input
    ./aoc.sh submit YEAR DAY PART [ANSWER]    submit an answer (runs the solution if no ANSWER)
    ./aoc.sh new [YEAR] [DAY]                 create a solution file from the template
    ./aoc.sh status                           show which days have a solution written
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
SOLUTIONS = ROOT / "solutions"
INPUTS = ROOT / "inputs"
PUZZLES = ROOT / "puzzles"  # cached puzzle text (git-ignored, like inputs)
TEMPLATE = ROOT / "aoc" / "template.py"
TOKEN_FILE = ROOT / ".session"

FIRST_YEAR = 2022
LAST_YEAR = 2026
EST = ZoneInfo("America/New_York")  # puzzles unlock at midnight EST/UTC-5


def days_in(year: int) -> int:
    """Since 2025 Advent of Code has 12 puzzles instead of 25."""
    return 25 if year < 2025 else 12


def unlock_time(year: int, day: int) -> dt.datetime:
    return dt.datetime(year, 12, day, tzinfo=EST)


def today() -> tuple[int, int]:
    now = dt.datetime.now(EST)
    if now.month == 12 and 1 <= now.day <= days_in(now.year):
        return now.year, now.day
    raise SystemExit("It's not an Advent of Code day right now; give YEAR and DAY.")


def resolve(year: int | None, day: int | None) -> tuple[int, int]:
    if year is None and day is None:
        return today()
    if day is None:  # a single number: treat it as a day of the current/latest year
        now = dt.datetime.now(EST)
        latest = now.year if now.month == 12 else now.year - 1
        year, day = min(max(latest, FIRST_YEAR), LAST_YEAR), year
    if not FIRST_YEAR <= year <= LAST_YEAR:
        raise SystemExit(f"Year must be {FIRST_YEAR}-{LAST_YEAR}.")
    if not 1 <= day <= days_in(year):
        raise SystemExit(f"{year} has days 1-{days_in(year)}.")
    return year, day


def solution_path(year: int, day: int) -> Path:
    return SOLUTIONS / str(year) / f"day{day:02d}.py"


def input_path(year: int, day: int) -> Path:
    return INPUTS / str(year) / f"day{day:02d}.txt"


# --------------------------------------------------------------------- network

def session_token() -> str:
    token = os.environ.get("AOC_SESSION") or (
        TOKEN_FILE.read_text().strip() if TOKEN_FILE.exists() else ""
    )
    if not token:
        raise SystemExit(
            "No session token. Log in at adventofcode.com, copy the 'session' cookie\n"
            f"and put it in {TOKEN_FILE} (or set AOC_SESSION)."
        )
    return token


def request(url: str, data: dict | None = None) -> str:
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, headers={
        "Cookie": f"session={session_token()}",
        # AoC asks automated tools to identify themselves; set AOC_USER_AGENT to add contact info.
        "User-Agent": os.environ.get("AOC_USER_AGENT", "personal-aoc-runner (python urllib)"),
    })
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.read().decode()
    except urllib.error.HTTPError as e:
        if e.code in (400, 500):
            raise SystemExit("Request rejected: your session token is probably expired.")
        if e.code == 404:
            raise SystemExit("Not found: the puzzle is probably not unlocked yet.")
        raise


def fetch_input(year: int, day: int, force: bool = False) -> Path:
    path = input_path(year, day)
    if path.exists() and not force:
        return path
    wait = (unlock_time(year, day) - dt.datetime.now(EST)).total_seconds()
    if wait > 0:
        raise SystemExit(f"{year} day {day} unlocks in {dt.timedelta(seconds=int(wait))}.")
    text = request(f"https://adventofcode.com/{year}/day/{day}/input")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    print(f"Saved input to {path.relative_to(ROOT)}")
    return path


def submit(year: int, day: int, part: int, answer: str) -> None:
    html = request(
        f"https://adventofcode.com/{year}/day/{day}/answer",
        {"level": str(part), "answer": answer},
    )
    match = re.search(r"<article><p>(.*?)</p></article>", html, re.S)
    msg = re.sub(r"<[^>]+>", "", match.group(1)) if match else html
    print(re.sub(r"\s+", " ", msg).strip())


def puzzle_path(year: int, day: int) -> Path:
    return PUZZLES / str(year) / f"day{day:02d}.html"


def fetch_puzzle(year: int, day: int, force: bool = False) -> str:
    """Puzzle description as HTML (only the <article> parts), cached in puzzles/.

    The page you get while logged in also contains part 2 and your earlier
    answers once part 1 is solved, so refresh it (force=True) after a star.
    """
    path = puzzle_path(year, day)
    if path.exists() and not force:
        return path.read_text()
    wait = (unlock_time(year, day) - dt.datetime.now(EST)).total_seconds()
    if wait > 0:
        raise SystemExit(f"{year} day {day} unlocks in {dt.timedelta(seconds=int(wait))}.")
    page = request(f"https://adventofcode.com/{year}/day/{day}")
    articles = re.findall(r"<article\b.*?</article>", page, re.S)
    answers = re.findall(r"<p>Your puzzle answer was.*?</p>", page, re.S)
    html = "\n".join(articles + answers)
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(html)
    return html


def stars(year: int, day: int) -> int:
    """Stars earned for a day, judged from the cached puzzle page (0 if unknown)."""
    path = puzzle_path(year, day)
    if not path.exists():
        return 0
    return min(path.read_text().count("Your puzzle answer was"), 2)


# ------------------------------------------------------------------- solutions

def load(year: int, day: int):
    path = solution_path(year, day)
    if not path.exists():
        raise SystemExit(f"No solution file yet; run: ./aoc.sh new {year} {day}")
    spec = importlib.util.spec_from_file_location(f"y{year}_day{day:02d}", path)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT))  # lets solutions `from aoc.utils import ...`
    spec.loader.exec_module(module)
    return module


def run_part(module, part: int, data: str):
    fn = getattr(module, f"part{part}")
    start = time.perf_counter()
    result = fn(data)
    return result, time.perf_counter() - start


def fmt_time(seconds: float) -> str:
    return f"{seconds * 1000:.1f} ms" if seconds < 1 else f"{seconds:.2f} s"


def cmd_run(args) -> int:
    year, day = resolve(args.year, args.day)
    module = load(year, day)
    parts = [args.part] if args.part else [1, 2]
    failed = False

    if args.example:
        examples = getattr(module, "EXAMPLE", "")
        if not examples.strip():
            raise SystemExit("Paste the example into EXAMPLE in the solution file first.")
        expected = getattr(module, "EXAMPLE_ANSWERS", (None, None))
        example2 = getattr(module, "EXAMPLE2", "") or examples
        print(f"== {year} day {day} (example) ==")
        for p in parts:
            result, took = run_part(module, p, example2 if p == 2 else examples)
            want = expected[p - 1]
            mark = ""
            if want is not None:
                ok = str(result) == str(want)
                failed |= not ok
                mark = "  OK" if ok else f"  FAIL (expected {want})"
            print(f"Part {p}: {result}  [{fmt_time(took)}]{mark}")
        return 1 if failed else 0

    data = fetch_input(year, day).read_text()
    print(f"== {year} day {day} ==")
    for p in parts:
        result, took = run_part(module, p, data)
        print(f"Part {p}: {result}  [{fmt_time(took)}]")
    return 0


def cmd_fetch(args) -> int:
    year, day = resolve(args.year, args.day)
    fetch_input(year, day, force=args.force)
    return 0


def cmd_submit(args) -> int:
    year, day = resolve(args.year, args.day)
    answer = args.answer
    if answer is None:
        module = load(year, day)
        result, _ = run_part(module, args.part, fetch_input(year, day).read_text())
        if result is None:
            raise SystemExit(f"part{args.part} returned None; nothing to submit.")
        answer = str(result)
    print(f"Submitting {year} day {day} part {args.part}: {answer}")
    submit(year, day, args.part, answer)
    return 0


def cmd_new(args) -> int:
    year, day = resolve(args.year, args.day)
    path = solution_path(year, day)
    if path.exists():
        print(f"{path.relative_to(ROOT)} already exists.")
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(TEMPLATE.read_text().format(year=year, day=day))
    print(f"Created {path.relative_to(ROOT)}")
    return 0


def is_started(path: Path) -> bool:
    """A solution counts as started once part1 no longer just returns None."""
    if not path.exists():
        return False
    body = path.read_text().split("def part1", 1)[-1].split("def part2", 1)[0]
    return "return None" not in body


def cmd_status(args) -> int:
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        n = days_in(year)
        marks = "".join(
            "*" if is_started(solution_path(year, d)) else "." for d in range(1, n + 1)
        )
        done = marks.count("*")
        print(f"{year}  {marks:<25}  {done:>2}/{n}")
    print("\n* = part 1 written, . = untouched")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="aoc", description="Advent of Code runner")
    sub = parser.add_subparsers(dest="cmd", required=True)

    def number(text: str) -> int:
        """Accept '2' as well as 'day02', so an editor can pass the file name."""
        return int(text.removeprefix("day"))

    def year_day(p):
        p.add_argument("year", type=int, nargs="?")
        p.add_argument("day", type=number, nargs="?")

    p = sub.add_parser("run", help="run a solution")
    year_day(p)
    p.add_argument("-e", "--example", action="store_true", help="use EXAMPLE from the file")
    p.add_argument("-p", "--part", type=int, choices=(1, 2))
    p.set_defaults(fn=cmd_run)

    p = sub.add_parser("fetch", help="download puzzle input")
    year_day(p)
    p.add_argument("-f", "--force", action="store_true", help="download again")
    p.set_defaults(fn=cmd_fetch)

    p = sub.add_parser("submit", help="submit an answer")
    p.add_argument("year", type=int)
    p.add_argument("day", type=int)
    p.add_argument("part", type=int, choices=(1, 2))
    p.add_argument("answer", nargs="?")
    p.set_defaults(fn=cmd_submit)

    p = sub.add_parser("new", help="create a solution file from the template")
    year_day(p)
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("status", help="show progress")
    p.set_defaults(fn=cmd_status)

    args = parser.parse_args(argv)
    return args.fn(args)

"""Web editor for the Advent of Code workspace: puzzle text next to a code editor.

It works on the same files as ./aoc.sh (solutions/, inputs/, puzzles/) and runs
solutions through the CLI in a separate process, so a stuck solution can be stopped.

Run locally:  python -m flask --app web.app run   (from the project root)
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from aoc import cli  # noqa: E402

RUN_TIMEOUT = int(os.environ.get("RUN_TIMEOUT", "120"))  # seconds
GIT_PUSH = os.environ.get("GIT_PUSH", "1") == "1"

app = Flask(__name__, static_folder="static", static_url_path="/static")

# Only one solution runs at a time; the Stop button kills it.
_running: dict[str, subprocess.Popen] = {}
_lock = threading.Lock()


class BadRequest(Exception):
    pass


@app.errorhandler(BadRequest)
def bad_request(e):
    return jsonify(error=str(e)), 400


def year_day(year: int, day: int) -> tuple[int, int]:
    if not cli.FIRST_YEAR <= year <= cli.LAST_YEAR:
        raise BadRequest(f"Year must be {cli.FIRST_YEAR}-{cli.LAST_YEAR}.")
    if not 1 <= day <= cli.days_in(year):
        raise BadRequest(f"{year} has days 1-{cli.days_in(year)}.")
    return year, day


def aoc(*args: str, timeout: int = RUN_TIMEOUT) -> dict:
    """Run `python -m aoc ...` in the project root and capture its output."""
    cmd = [sys.executable, "-u", "-m", "aoc", *args]
    start = time.perf_counter()
    proc = subprocess.Popen(
        cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        start_new_session=True,  # own process group, so Stop also kills children
    )
    with _lock:
        _running["current"] = proc
    try:
        out, _ = proc.communicate(timeout=timeout)
        timed_out = False
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        out, _ = proc.communicate()
        timed_out = True
    finally:
        with _lock:
            _running.pop("current", None)
    if timed_out:
        out += f"\n[stopped: took longer than {timeout} s]"
    elif proc.returncode < 0:
        out += "\n[stopped]"
    return {
        "output": out,
        "code": proc.returncode,
        "seconds": round(time.perf_counter() - start, 2),
    }


def git(*args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


# ------------------------------------------------------------------------ pages

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# -------------------------------------------------------------------------- api

@app.get("/api/overview")
def overview():
    years = []
    for year in range(cli.LAST_YEAR, cli.FIRST_YEAR - 1, -1):
        days = []
        for day in range(1, cli.days_in(year) + 1):
            days.append({
                "day": day,
                "started": cli.is_started(cli.solution_path(year, day)),
                "stars": cli.stars(year, day),
                "unlocked": cli.unlock_time(year, day) <= cli.dt.datetime.now(cli.EST),
            })
        years.append({"year": year, "days": days})
    return jsonify(years=years)


@app.get("/api/puzzle/<int:year>/<int:day>")
def puzzle(year: int, day: int):
    year, day = year_day(year, day)
    force = request.args.get("refresh") == "1"
    try:
        html = cli.fetch_puzzle(year, day, force=force)
    except SystemExit as e:  # the CLI reports problems this way
        raise BadRequest(str(e))
    # Make links work outside adventofcode.com.
    html = re.sub(r'href="/', 'href="https://adventofcode.com/', html)
    return jsonify(html=html, stars=cli.stars(year, day))


@app.get("/api/solution/<int:year>/<int:day>")
def get_solution(year: int, day: int):
    year, day = year_day(year, day)
    path = cli.solution_path(year, day)
    if path.exists():
        return jsonify(code=path.read_text(), exists=True)
    return jsonify(code=cli.TEMPLATE.read_text().format(year=year, day=day), exists=False)


@app.put("/api/solution/<int:year>/<int:day>")
def save_solution(year: int, day: int):
    year, day = year_day(year, day)
    code = (request.get_json(silent=True) or {}).get("code")
    if not isinstance(code, str):
        raise BadRequest("Missing code.")
    path = cli.solution_path(year, day)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(code)
    return jsonify(saved=True, started=cli.is_started(path))


@app.get("/api/input/<int:year>/<int:day>")
def get_input(year: int, day: int):
    year, day = year_day(year, day)
    try:
        path = cli.fetch_input(year, day)
    except SystemExit as e:
        raise BadRequest(str(e))
    return jsonify(text=path.read_text())


@app.post("/api/run/<int:year>/<int:day>")
def run(year: int, day: int):
    year, day = year_day(year, day)
    body = request.get_json(silent=True) or {}
    args = ["run", str(year), str(day)]
    if body.get("example"):
        args.append("-e")
    if body.get("part") in (1, 2):
        args += ["-p", str(body["part"])]
    if _running:
        raise BadRequest("Another solution is still running; stop it first.")
    result = aoc(*args)
    # "Part 1: 1234  [3.2 ms]" -> answers the Submit buttons can use
    result["answers"] = {
        m[0]: m[1] for m in re.findall(r"^Part (\d): (.*?)  \[", result["output"], re.M)
    }
    return jsonify(result)


@app.post("/api/stop")
def stop():
    with _lock:
        proc = _running.get("current")
    if proc:
        os.killpg(proc.pid, signal.SIGKILL)
    return jsonify(stopped=bool(proc))


@app.post("/api/submit/<int:year>/<int:day>/<int:part>")
def submit(year: int, day: int, part: int):
    year, day = year_day(year, day)
    if part not in (1, 2):
        raise BadRequest("Part must be 1 or 2.")
    answer = str((request.get_json(silent=True) or {}).get("answer", "")).strip()
    if not answer or answer == "None":
        raise BadRequest("Run your solution first; there is no answer to submit.")
    result = aoc("submit", str(year), str(day), str(part), answer, timeout=60)
    correct = "That's the right answer" in result["output"]
    already = "Did you already complete it" in result["output"]
    if correct or already:
        try:  # reload the page so part 2 and the star show up
            cli.fetch_puzzle(year, day, force=True)
        except SystemExit:
            pass
    result["correct"] = correct
    return jsonify(result)


@app.get("/api/git/<int:year>/<int:day>")
def git_status(year: int, day: int):
    year, day = year_day(year, day)
    rel = str(cli.solution_path(year, day).relative_to(ROOT))
    _, out = git("status", "--porcelain", "--", rel)
    return jsonify(changed=bool(out))


@app.post("/api/commit/<int:year>/<int:day>")
def commit(year: int, day: int):
    year, day = year_day(year, day)
    path = cli.solution_path(year, day)
    if not cli.is_started(path):
        raise BadRequest("This day is still the untouched template; nothing to commit.")
    rel = str(path.relative_to(ROOT))
    log = []
    _, out = git("status", "--porcelain", "--", rel)
    if not out:
        raise BadRequest("No changes to commit for this day.")
    _, head = git("log", "--format=%s", "-n", "50")
    message = f"Solve {year} day {day}"
    if message in head.splitlines():
        message = f"Update {year} day {day}"
    for args in (("add", "--", rel), ("commit", "-m", message, "--", rel)):
        code, out = git(*args)
        log.append(f"$ git {' '.join(args)}\n{out}")
        if code:
            return jsonify(ok=False, log="\n".join(log)), 500
    if GIT_PUSH:
        for args in (("pull", "--rebase", "--autostash"), ("push",)):
            code, out = git(*args)
            log.append(f"$ git {' '.join(args)}\n{out}")
            if code:
                return jsonify(ok=False, log="\n".join(log)), 500
    return jsonify(ok=True, message=message, log="\n".join(log))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "8890")), debug=True)

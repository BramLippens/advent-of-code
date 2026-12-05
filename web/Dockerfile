# AoC Workbench. Build from the project root:  docker build -f web/Dockerfile .
# The project folder itself is mounted at /repo at runtime, so edits made in the
# web editor land in the git working tree (see README for the compose file).
FROM python:3.15-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git openssh-client \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir flask gunicorn

# uid 1000 matches the usual first user on the host, so files stay owned by you.
# ssh (for git push) refuses to run for a uid without an account, so make one.
RUN useradd --uid 1000 --create-home --home-dir /home/app app
USER app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /repo
EXPOSE 8000
CMD ["gunicorn", "-b", "0.0.0.0:8000", "-w", "1", "--threads", "8", "--timeout", "0", "web.app:app"]

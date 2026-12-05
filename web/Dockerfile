# AoC Workbench. Build from the project root:  docker build -f web/Dockerfile .
# The project folder itself is mounted at /repo at runtime, so edits made in the
# web editor land in the git working tree (see README for the compose file).
FROM python:3.15-slim

RUN apt-get update \
 && apt-get install -y --no-install-recommends git openssh-client \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir flask gunicorn

ENV HOME=/home/app \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
RUN mkdir -p /home/app && chmod 777 /home/app

WORKDIR /repo
EXPOSE 8000
CMD ["gunicorn", "-b", "0.0.0.0:8000", "-w", "1", "--threads", "8", "--timeout", "0", "web.app:app"]

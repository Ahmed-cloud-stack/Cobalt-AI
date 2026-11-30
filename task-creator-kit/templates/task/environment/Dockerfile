FROM python:3.12-slim-bookworm
RUN apt-get update \
 && apt-get install -y tmux=3.3a-3 \
 && command -v tmux \
 && tmux -V \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# COPY deployed files explicitly.

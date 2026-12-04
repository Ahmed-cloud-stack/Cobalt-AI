FROM python:3.12-slim-bookworm
RUN apt-get update \
    && apt-get install -y --no-install-recommends tmux \
    && command -v tmux \
    && tmux -V \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . /app/

FROM python:3.12-slim-bookworm@sha256:e697c81897302a4c4333bade000d98038fbb21eb064f8ee1fd42d02ebcd9d337
RUN apt-get update \
 && apt-get install -y tmux=3.3a-3 \
 && command -v tmux \
 && tmux -V \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY reconcile.py sample.json ./
RUN chmod 0644 /app/reconcile.py /app/sample.json

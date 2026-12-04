FROM python:3.12-slim-bookworm
RUN apt-get update \
 && apt-get install -y --no-install-recommends docker.io git tmux \
 && command -v tmux && tmux -V \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY task_factory ./task_factory
RUN pip install --no-cache-dir .
ENV TASK_FACTORY_ROOT=/data
EXPOSE 8000
CMD ["task-factory-web", "--host", "0.0.0.0", "--port", "8000"]

FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates procps ripgrep && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://github.com/openai/codex/releases/download/rust-v0.180.0/codex-x86_64-unknown-linux-musl.tar.gz | tar xz -C /tmp && mv /tmp/codex-x86_64-unknown-linux-musl /usr/local/bin/codex && codex --version

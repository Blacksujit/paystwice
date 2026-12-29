FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates procps ripgrep && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://github.com/anomalyco/opencode/releases/download/v2.7.0/opencode-linux-x64.tar.gz | tar xz -C /usr/local/bin && opencode --version

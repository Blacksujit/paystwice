FROM python:3.14-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates procps ripgrep build-essential && rm -rf /var/lib/apt/lists/*
RUN mkdir /src && curl -fsSL https://github.com/NousResearch/hermes-agent/archive/refs/tags/v1.1.2.tar.gz | tar xz -C /src --strip-components=1
RUN cd /src && pip install --no-cache-dir -e ".[mcp]"

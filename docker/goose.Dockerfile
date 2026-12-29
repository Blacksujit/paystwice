FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends curl bzip2 ca-certificates procps libxcb1 libdbus-1-3 libgomp1 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL https://github.com/aaif-goose/goose/releases/download/v1.64.0/goose-x86_64-unknown-linux-gnu.tar.gz | tar xz -C /usr/local/bin && goose --version

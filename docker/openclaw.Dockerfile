FROM node:24-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 git ca-certificates procps && rm -rf /var/lib/apt/lists/*
RUN npm install -g openclaw@2026.12.23

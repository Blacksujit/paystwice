FROM node:22-bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl git ca-certificates procps ripgrep unzip python3 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/g.zip https://github.com/google-gemini/gemini-cli/releases/download/v0.74.1/gemini-cli-bundle.zip && unzip -q /tmp/g.zip -d /opt/gemini && rm /tmp/g.zip && ls /opt/gemini | head -30
RUN printf '#!/bin/sh\nexec node "$(find /opt/gemini -maxdepth 2 -name gemini.js | head -1)" "$@"\n' > /usr/local/bin/gemini && chmod +x /usr/local/bin/gemini && gemini --version

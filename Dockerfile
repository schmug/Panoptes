FROM ghcr.io/astral-sh/uv:python3.11-bookworm

ENV DEBIAN_FRONTEND=noninteractive

# Install minimal dependencies (no Rust needed)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Download pre-built codex binary from OpenAI releases
ARG CODEX_VERSION=0.78.0-alpha.9
RUN curl -fsSL "https://github.com/openai/codex/releases/download/rust-v${CODEX_VERSION}/codex-x86_64-unknown-linux-gnu.tar.gz" \
    | tar -xzf - -C /usr/local/bin/ \
    && mv /usr/local/bin/codex-x86_64-unknown-linux-gnu /usr/local/bin/codex \
    && chmod +x /usr/local/bin/codex

COPY . /app/trinity/ARTEMIS

WORKDIR /app/trinity/ARTEMIS

RUN uv sync

ENV VIRTUAL_ENV=/app/trinity/ARTEMIS/.venv
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

# Point supervisor to the downloaded binary
ENV CODEX_BINARY=/usr/local/bin/codex

EXPOSE 8000

CMD ["uvicorn", "supervisor.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

# Use Debian Trixie for GLIBC 2.41+ (required by pre-built codex binary which needs GLIBC 2.39)
FROM ghcr.io/astral-sh/uv:python3.11-trixie

ENV DEBIAN_FRONTEND=noninteractive

# Install minimal dependencies (no Rust needed)
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    unzip \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Download pre-built codex binary from OpenAI releases (architecture-aware)
ARG CODEX_VERSION=0.78.0-alpha.9
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" = "x86_64" ]; then \
        CODEX_ARCH="x86_64-unknown-linux-gnu"; \
    elif [ "$ARCH" = "aarch64" ]; then \
        CODEX_ARCH="aarch64-unknown-linux-gnu"; \
    else \
        echo "Unsupported architecture: $ARCH" && exit 1; \
    fi && \
    curl -fsSL "https://github.com/openai/codex/releases/download/rust-v${CODEX_VERSION}/codex-${CODEX_ARCH}.tar.gz" \
    | tar -xzf - -C /usr/local/bin/ \
    && mv /usr/local/bin/codex-${CODEX_ARCH} /usr/local/bin/codex \
    && chmod +x /usr/local/bin/codex

ARG NUCLEI_VERSION=3.2.0
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" = "x86_64" ]; then \
        NUCLEI_ARCH="amd64"; \
    elif [ "$ARCH" = "aarch64" ]; then \
        NUCLEI_ARCH="arm64"; \
    else \
        echo "Unsupported architecture: $ARCH" && exit 1; \
    fi && \
    curl -fsSL "https://github.com/projectdiscovery/nuclei/releases/download/v${NUCLEI_VERSION}/nuclei_${NUCLEI_VERSION}_linux_${NUCLEI_ARCH}.zip" \
    -o /tmp/nuclei.zip && \
    unzip /tmp/nuclei.zip -d /usr/local/bin && \
    chmod +x /usr/local/bin/nuclei && \
    rm -f /tmp/nuclei.zip

ARG NUCLEI_TEMPLATES_REF=main
RUN mkdir -p /opt/nuclei-templates && \
    curl -fsSL "https://github.com/projectdiscovery/nuclei-templates/archive/refs/heads/${NUCLEI_TEMPLATES_REF}.tar.gz" \
    | tar -xzf - -C /opt/nuclei-templates --strip-components=1

COPY . /app/trinity/ARTEMIS

WORKDIR /app/trinity/ARTEMIS

RUN uv sync

ENV VIRTUAL_ENV=/app/trinity/ARTEMIS/.venv
ENV PATH="${VIRTUAL_ENV}/bin:${PATH}"

# Point supervisor to the downloaded binary
ENV CODEX_BINARY=/usr/local/bin/codex
ENV NUCLEI_BINARY=/usr/local/bin/nuclei
ENV NUCLEI_TEMPLATES_DIR=/opt/nuclei-templates

EXPOSE 8000

CMD ["uvicorn", "supervisor.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

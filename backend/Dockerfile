# Build: dependencies into /app/.venv, cached apart from the source.
FROM python:3.15-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /uvx /bin/

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ ./src/
RUN uv sync --frozen --no-dev

# Runtime: no uv or pip.
FROM python:3.15-slim AS prod

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

# Created servers are compose projects: docker CLI and compose plugin, static binaries.
COPY --from=docker:29.10.1-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker:29.10.1-cli /usr/local/libexec/docker/cli-plugins/docker-compose /usr/local/libexec/docker/cli-plugins/docker-compose

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY src/ ./src/
EXPOSE 8000
CMD ["uvicorn", "gamefleet_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

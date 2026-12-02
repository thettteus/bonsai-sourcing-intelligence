# UI build
FROM node:24-slim AS ui
WORKDIR /ui
COPY ui/package.json ui/package-lock.json ui/.npmrc ./
RUN npm ci --no-audit --no-fund
COPY ui/ ./
RUN npm run build

# Python runtime serving API and built UI from one origin
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.28 /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project
COPY alembic.ini ./
COPY src ./src
RUN uv sync --locked --no-dev
COPY --from=ui /ui/dist ./ui-dist

RUN useradd --system --no-create-home bonsai
USER bonsai
ENV PATH=/app/.venv/bin:$PATH UI_DIST_DIR=/app/ui-dist
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --start-period=10s --retries=5 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"]

# shortcut: migrations run at startup of the single app container; move to a one-off job if the app ever scales out
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn bonsai.api.app:create_app --factory --host 0.0.0.0 --port 8000"]

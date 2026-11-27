# ---- frontend build ----
FROM node:22-alpine AS frontend
WORKDIR /fe
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ .
RUN pnpm build

# ---- backend + static ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    STATIC_DIR=/app/static \
    SQLITE_PATH=/data/graduation.db

WORKDIR /app

RUN addgroup --system app && adduser --system --ingroup app app
RUN mkdir -p /data && chown app:app /data

# gosu: start as root only long enough to chown the SQLite volume,
# then drop privileges to the app user.
RUN apt-get update \
    && apt-get install -y --no-install-recommends gosu \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt .
RUN pip install -r requirements.txt

COPY backend/ .
COPY --from=frontend /fe/dist /app/static

RUN chmod +x entrypoint.sh && chown -R app:app /app

EXPOSE 8000
ENTRYPOINT ["./entrypoint.sh"]
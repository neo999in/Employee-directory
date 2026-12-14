# syntax=docker/dockerfile:1
# Single image: React frontend + FastAPI backend + SQLite database.
#   docker build -t employee-directory .
#   docker run -p 8000:8000 -v employee_data:/app/data employee-directory
# App, API and docs are all on http://localhost:8000

# ---- Stage 1: build the frontend ----
FROM node:20-alpine AS frontend
WORKDIR /frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
# Same origin as the API, so a relative URL works anywhere
ENV VITE_API_BASE_URL=/api
RUN npm run build

# ---- Stage 2: backend serving the API and the built frontend ----
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATABASE_URL=sqlite:////app/data/employees.db \
    STATIC_DIR=/app/static

# Pull in fixed Debian packages: the base image lags behind security updates and the
# Jenkins Trivy gate fails the build on fixable HIGH/CRITICAL OS vulnerabilities.
# The date arg (set by the pipeline) invalidates this layer daily so it never goes stale.
ARG SECURITY_UPDATES_DATE=none
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY --from=frontend /frontend/dist ./static

# Run as non-root; /app/data holds the SQLite file (mount a volume to persist it)
RUN useradd --create-home appuser && mkdir -p /app/data && chown -R appuser /app
USER appuser
VOLUME /app/data

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://localhost:%s/health' % os.environ.get('PORT', '8000'))"

# Honors $PORT (e.g. on PaaS hosts), defaults to 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

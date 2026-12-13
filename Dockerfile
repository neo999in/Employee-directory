# syntax=docker/dockerfile:1
# Root Dockerfile: builds the backend API (FastAPI + Uvicorn) from the repo root.
# The frontend has its own Dockerfile in ./frontend (see docker-compose.yml).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Pull in fixed Debian packages: the base image lags behind security updates and the
# Jenkins Trivy gate fails the build on fixable HIGH/CRITICAL OS vulnerabilities.
# The date arg (set by the pipeline) invalidates this layer daily so it never goes stale.
ARG SECURITY_UPDATES_DATE=none
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install dependencies first for layer caching
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend application code
COPY backend/ .

# Run as non-root
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Honors $PORT (e.g. on PaaS hosts), defaults to 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]

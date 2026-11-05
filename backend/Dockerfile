# ============================================================
# Lightweight Backend Dockerfile (Python 3.12 Slim)
# ============================================================
FROM python:3.12-slim

# Prevent Python from writing .pyc files & enable unbuffered standard I/O
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

# Install minimal build tools for compiled wheels, install python deps, then purge build tools
COPY backend/requirements.txt requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt \
    && apt-get purge -y --auto-remove build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy backend source code and initial data
COPY backend/ /app/backend/
COPY data/ /app/data/
COPY main.py /app/main.py

# Create non-root user for container security
RUN useradd -m -u 1000 appuser && \
    mkdir -p /app/data/chroma /app/data/documents && \
    chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

# Native Python healthcheck testing FastAPI /health endpoint
HEALTHCHECK --interval=10s --timeout=5s --start-period=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]

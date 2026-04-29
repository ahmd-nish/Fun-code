FROM python:3.12-slim AS base

WORKDIR /app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app

# ── System deps ───────────────────────────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# ── Python deps ───────────────────────────────────────────────────────────────
COPY pyproject.toml .
RUN pip install --no-cache-dir ".[dev]"

# ── App source ────────────────────────────────────────────────────────────────
COPY . .

# ── Production stage ──────────────────────────────────────────────────────────
FROM base AS production

RUN pip install --no-cache-dir . && \
    useradd --system --no-create-home appuser
USER appuser

EXPOSE 8000
CMD ["gunicorn", "src.main:app", \
     "--worker-class", "uvicorn.workers.UvicornWorker", \
     "--workers", "4", \
     "--bind", "0.0.0.0:8000", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]

# ── Development stage ─────────────────────────────────────────────────────────
FROM base AS development

EXPOSE 8000
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

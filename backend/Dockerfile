FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/app/.cache/huggingface \
    SAHAAY_MODEL_OUTPUT_DIR=/app/models/muril_calibrated_v2

WORKDIR /app

# Install curl for container HEALTHCHECK and clean apt cache
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user for runtime execution
RUN groupadd --gid 10001 sahhay \
    && useradd --uid 10001 --gid sahhay --create-home --shell /usr/sbin/nologin sahhay

# Install pinned backend and ML dependencies
COPY requirements.txt requirements-ml.txt ./
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt -r requirements-ml.txt

# Copy backend application, migrations, configs, and tests
COPY app/ ./app/
COPY alembic/ ./alembic/
COPY alembic.ini ./
COPY configs/ ./configs/
COPY tests/ ./tests/

# Prepare mount points with non-root ownership
RUN mkdir -p /app/.cache/huggingface /app/mlflow_data /app/data_db /app/models/muril_calibrated_v2 /app/backend/mlruns /app/mlruns \
    && chown -R sahhay:sahhay /app

USER sahhay

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8000/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

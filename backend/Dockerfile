FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Local packages + backend source
COPY packages/scanner /app/packages/scanner
COPY packages/assessment /app/packages/assessment
COPY packages/crypto_bench /app/packages/crypto_bench
COPY backend /app/backend

# Install local packages first — backend declares them as runtime deps
RUN pip install --upgrade pip && \
    pip install /app/packages/scanner /app/packages/assessment /app/packages/crypto_bench && \
    pip install /app/backend

# Non-root user
RUN useradd --create-home --uid 1000 app && \
    chown -R app:app /app
USER app

WORKDIR /app/backend

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health/ready').read()" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

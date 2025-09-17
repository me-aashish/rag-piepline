# ---- Base ----
FROM python:3.11-slim as base
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /app

# ---- Builder ----
FROM base as builder
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ---- Runtime ----
FROM base as runtime
COPY --from=builder /usr/local /usr/local
COPY app.py .

# App environment
ENV EMBEDDER_PORT=3002
ENV EMBEDDING_MODEL=all-MiniLM-L6-v2

EXPOSE 3002
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "3002"]

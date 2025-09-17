FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip
RUN pip install --no-cache-dir -r requirements.txt

COPY ingest.py urls.txt /app/

ENV URLS_FILE=/app/urls.txt
ENV EMBEDDER_MODE=service
ENV EMBEDDER_URL=http://172.22.0.1:3002

CMD ["python", "ingest.py"]

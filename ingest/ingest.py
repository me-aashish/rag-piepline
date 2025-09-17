# ingest/ingest.py
import os
import time
import uuid
import json
import logging
from typing import List
import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from qdrant_client import QdrantClient
from qdrant_client.http import models as rest

from sentence_transformers import SentenceTransformer

from dotenv import load_dotenv
load_dotenv(".env")

QDRANT_URL = os.getenv("QDRANT_HTTP_URL", "http://172.22.0.1:6333")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "news")
URLS_FILE = os.getenv("URLS_FILE", "/app/urls.txt")
EMBEDDER_MODE = os.getenv("EMBEDDER_MODE", "service")  
EMBEDDER_URL = os.getenv("EMBEDDER_URL", "http://172.22.0.1:3002")
MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE_WORDS", "600"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP_WORDS", "100"))
BATCH_SIZE = int(os.getenv("BATCH_SIZE", "64"))
DISTANCE = os.getenv("COLLECTION_DISTANCE", "cosine").upper()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ingest")

_local_model = None

def load_local_model():
    global _local_model
    if _local_model is None:
        logger.info("Loading local embedding model: %s", MODEL_NAME)
        _local_model = SentenceTransformer(MODEL_NAME)
    return _local_model

def fetch_article_text(url: str, timeout=10) -> dict:
    headers = {"User-Agent": "rag-ingest-bot/1.0"}
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        
        title = (soup.title.string if soup.title else "") or ""
        
        for s in soup(["script", "style", "header", "footer", "nav", "aside"]):
            s.decompose()
        text = soup.get_text(separator="\n")
        
        lines = [line.strip() for line in text.splitlines()]
        text = "\n".join([l for l in lines if l])
        return {"title": title, "text": text}
    except Exception as e:
        logger.exception("Failed to fetch %s: %s", url, e)
        return {"title": "", "text": ""}

def chunk_text_by_words(text: str, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP) -> List[str]:
    words = text.split()
    if len(words) <= size:
        return [" ".join(words)]
    chunks = []
    start = 0
    while start < len(words):
        end = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))
        start = max(end - overlap, end)
    return chunks

def embed_texts(texts: List[str]) -> List[List[float]]:
    if EMBEDDER_MODE == "service":
        resp = requests.post(
            f"{EMBEDDER_URL}/embed",
            json={"texts": texts},
            headers={"Content-Type": "application/json"},
            timeout=60
        )
        resp.raise_for_status()
        return resp.json()["embeddings"]
    else:
        model = load_local_model()
        embs = model.encode(texts, show_progress_bar=False, convert_to_numpy=False)
        return [list(e) for e in embs]

def ensure_collection(client: QdrantClient, vector_size: int):
    try:
        existing = client.get_collection(collection_name=COLLECTION_NAME)
        logger.info("Collection exists: %s", COLLECTION_NAME)
    except Exception:
        logger.info("Creating collection: %s (vector_size=%s, distance=%s)", COLLECTION_NAME, vector_size, DISTANCE)
        client.recreate_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=rest.VectorParams(size=vector_size, distance=rest.Distance[ DISTANCE ])
        )

def upsert_points(client: QdrantClient, points):
    
    for i in range(0, len(points), BATCH_SIZE):
        batch = points[i:i+BATCH_SIZE]
        client.upsert(collection_name=COLLECTION_NAME, points=batch)
        logger.info("Upserted batch %d..%d", i, i+len(batch))

def main():
    
    if not os.path.exists(URLS_FILE):
        logger.error("URLs file not found: %s", URLS_FILE)
        return
    with open(URLS_FILE, "r") as f:
        urls = [l.strip() for l in f if l.strip()]
    if not urls:
        logger.error("No URLs found in %s", URLS_FILE)
        return

    client = QdrantClient(url=QDRANT_URL)
    all_points = []

    for url in tqdm(urls, desc="URLs"):
        meta = fetch_article_text(url)
        title, text = meta.get("title",""), meta.get("text","")
        if not text or len(text.split()) < 40:
            logger.warning("Skipping short/empty article: %s", url)
            continue

        chunks = chunk_text_by_words(text)
        
        for i in range(0, len(chunks), BATCH_SIZE):
            batch_chunks = chunks[i:i+BATCH_SIZE]
            try:
                embeddings = embed_texts(batch_chunks)
            except Exception as e:
                logger.exception("Embedding failed for url %s: %s", url, e)
                embeddings = [[0.0]] * len(batch_chunks)  # placeholder to skip
            for j, chunk in enumerate(batch_chunks):
                emb = embeddings[j]
                pid = f"{uuid.uuid4()}"
                payload = {
                    "title": title,
                    "url": url,
                    "chunk_text": chunk,
                    "original_words": len(chunk.split()),
                    "ingested_at": int(time.time())
                }
                point = rest.PointStruct(id=pid, vector=emb, payload=payload)
                all_points.append(point)

    if not all_points:
        logger.warning("No points to upsert.")
        return

    vector_size = len(all_points[0].vector)
    ensure_collection(client, vector_size)
    upsert_points(client, all_points)
    logger.info("Ingest complete: %d points inserted into %s", len(all_points), COLLECTION_NAME)

if __name__ == "__main__":
    main()

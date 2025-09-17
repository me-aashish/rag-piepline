import os
import logging
from typing import List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer
import numpy as np

from dotenv import load_dotenv
load_dotenv(".env")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("embedder")

MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
SERVER_PORT = int(os.getenv("EMBEDDER_PORT", "3002"))

app = FastAPI(title="Embedder", version="1.0")


model: SentenceTransformer | None = None

class EmbedRequest(BaseModel):
    texts: List[str]

class EmbedResponse(BaseModel):
    embeddings: List[List[float]]

@app.on_event("startup")
def load_model():
    global model
    logger.info("Loading embedding model: %s", MODEL_NAME)
    model = SentenceTransformer(MODEL_NAME)
    
    try:
        _ = model.encode(["warmup"], show_progress_bar=False)
        logger.info("Model loaded and warmed up.")
    except Exception as e:
        logger.exception("Model warmup failed: %s", e)

@app.get("/health")
def health():
    return {"status": "ok", "model": MODEL_NAME, "model_loaded": model is not None}

@app.post("/embed", response_model=EmbedResponse)
def embed(req: EmbedRequest):
    global model
    if model is None:
        raise HTTPException(status_code=503, detail="Model not loaded yet")
    texts = req.texts or []
    if not isinstance(texts, list) or not texts:
        raise HTTPException(status_code=400, detail="`texts` must be a non-empty list of strings")
    try:
        embeddings = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        
        return {"embeddings": [e.tolist() for e in embeddings]}
    except Exception as e:
        logger.exception("Embedding failed: %s", e)
        raise HTTPException(status_code=500, detail=str(e))

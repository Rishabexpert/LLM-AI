from fastapi import  BackgroundTasks, APIRouter
import json
import numpy as np
from filelock import FileLock, Timeout
from sentence_transformers import SentenceTransformer
from backend.utils.embedding_service import AdvancedRAGRetriever 
import threading

# --- CONFIG ---
JSONL_PATH = "data/property_data_clean.jsonl"
EMBEDDINGS_PATH = "data/embeddings.npy"
MODEL_NAME = "all-MiniLM-L6-v2"
BATCH_SIZE = 10000
# --------------

router = APIRouter()
LOCK_PATH = "/tmp/refresh_embeddings.lock"
# Global retriever and model (load once)
model = SentenceTransformer(MODEL_NAME)
retriever = AdvancedRAGRetriever(JSONL_PATH, EMBEDDINGS_PATH)

def regenerate_embeddings():
    """Recreates embeddings.npy and examples.json from JSONL, with locking and reload."""
    global retriever
    lock = FileLock(LOCK_PATH)

    try:
        with lock.acquire(timeout=2):
            print("🔄 Refresh started...", flush=True)

            examples = []
            embeddings = []

            batch_texts = []
            batch_items = []

            # --- identical logic to your working first file ---
            with open(JSONL_PATH, "r", encoding="utf-8") as f:
                for line_num, line in enumerate(f, start=1):
                    line = line.strip()
                    if not line:
                        continue

                    try:
                        item = json.loads(line)
                    except json.JSONDecodeError as e:
                        print(f"[⚠️ Warning] Bad JSON at line {line_num}: {e}")
                        continue

                    if "input" not in item:
                        print(f"[⚠️ Warning] Missing 'input' key at line {line_num}")
                        continue

                    flat_input = item["input"]
                    batch_texts.append(flat_input)
                    batch_items.append(item)

                    if len(batch_texts) == BATCH_SIZE:
                        batch_embeddings = model.encode(batch_texts)
                        embeddings.extend(batch_embeddings)
                        batch_texts, batch_items = [], []

            # --- process leftover batch ---
            if batch_texts:
                batch_embeddings = model.encode(batch_texts)
                embeddings.extend(batch_embeddings)

            # --- save results ---
            np.save(EMBEDDINGS_PATH, np.array(embeddings))

            print(f"✅ Saved {len(embeddings)} embeddings and {len(examples)} examples.")
            
            retriever = AdvancedRAGRetriever(JSONL_PATH, EMBEDDINGS_PATH)
            print("🔁 Retriever reloaded successfully.", flush=True)

    except Timeout:
        print("⚠️ Another process holds the lock. Skipping refresh.", flush=True)


@router.post("/retrain", summary="Refresh embeddings and reload retriever", tags=["Health Check"])
def refresh_embeddings(background_tasks: BackgroundTasks):
    """
    API endpoint to refresh embeddings and reload retriever in background.
    """
    lock = FileLock(LOCK_PATH)

    # Try to acquire lock non-blocking just to check status
    try:
        with lock.acquire(timeout=0.5):
            # We got the lock, release it immediately; just testing availability
            pass
    except Timeout:
        return {"status": "busy", "message": "Another refresh is already running."}

    background_tasks.add_task(regenerate_embeddings)
    return {"status": "started", "message": "Refresh process started in background."}

@router.get("/training-status", summary="Check refresh status", tags=["Health Check"])
def check_status():
    """Check whether refresh is running across all workers."""
    lock = FileLock(LOCK_PATH)
    try:
        with lock.acquire(timeout=0.5):
            # If we can acquire the lock, it means no one else holds it
            return {"refreshing": False}
    except Timeout:
        return {"refreshing": True}

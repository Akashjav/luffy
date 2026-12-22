import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np
import ollama

EMBED_MODEL = "nomic-embed-text"
DB_PATH = Path(__file__).parent / "luffy.db"
TOP_K = 3            # use at most 3 memories
MIN_SCORE = 0.52     # absolute rule: ignore memories below this score
RELATIVE_GAP = 0.10  # relative rule: ignore memories much worse than the best one


def _db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS memories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            embedding TEXT NOT NULL,
            created_at TEXT
        )
    """)
    return conn

USER_NAME = "Akash"


def _normalize(text: str) -> str:
    """Remove the user's name so it doesn't make unrelated memories look similar."""
    text = re.sub(rf"\b{USER_NAME}['’]s\b", "", text, flags=re.IGNORECASE)
    text = re.sub(rf"\b{USER_NAME}\b", "", text, flags=re.IGNORECASE)
    return " ".join(text.split())

def _embed(text: str, kind: str) -> np.ndarray:
    """kind is 'search_document' (for saving) or 'search_query' (for questions)."""
    response = ollama.embed(model=EMBED_MODEL, input=[f"{kind}: {_normalize(text)}"],
                            keep_alive="30m")
    vector = np.array(response.embeddings[0], dtype=np.float32)
    return vector / np.linalg.norm(vector)   # normalize to length 1


def add_memory(text: str) -> int:
    vector = _embed(text, "search_document")
    conn = _db()
    cursor = conn.execute(
        "INSERT INTO memories (text, embedding, created_at) VALUES (?, ?, ?)",
        (text, json.dumps(vector.tolist()), datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    memory_id = cursor.lastrowid
    conn.close()
    return memory_id


def search_memories(query: str, top_k: int = TOP_K, min_score: float = MIN_SCORE,
                    relative_gap: float = RELATIVE_GAP):
    """Returns a list of (score, id, text), best first."""
    query_vector = _embed(query, "search_query")

    conn = _db()
    rows = conn.execute("SELECT id, text, embedding FROM memories").fetchall()
    conn.close()

    results = []
    for memory_id, text, embedding_json in rows:
        vector = np.array(json.loads(embedding_json), dtype=np.float32)
        score = float(np.dot(query_vector, vector))
        if score >= min_score:
            results.append((score, memory_id, text))

    results.sort(reverse=True)

    if results:
        best = results[0][0]
        results = [r for r in results if r[0] >= best - relative_gap]

    return results[:top_k]


def all_memories():
    conn = _db()
    rows = conn.execute("SELECT id, text FROM memories ORDER BY id").fetchall()
    conn.close()
    return rows


def delete_memory(memory_id: int) -> bool:
    conn = _db()
    cursor = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted



def reembed_all() -> int:
    """Recalculate embeddings for every saved memory. Run this after changing _embed."""
    conn = _db()
    rows = conn.execute("SELECT id, text FROM memories").fetchall()
    for memory_id, text in rows:
        vector = _embed(text, "search_document")
        conn.execute("UPDATE memories SET embedding = ? WHERE id = ?",
                     (json.dumps(vector.tolist()), memory_id))
    conn.commit()
    conn.close()
    return len(rows)
"""RAG: find trusted notes in our question bank before asking Gemini."""
import json
import threading
from pathlib import Path

import chromadb

from .llm import AIError, embed

BANK = json.loads((Path(__file__).parent.parent / "data" / "question_bank.json").read_text("utf-8"))
BY_ID = {item["id"]: item for item in BANK}
_collection, _lock = None, threading.Lock()


def as_text(item):
    points = "\n".join("- " + p["point"] for p in item["points"])
    return f"Topic: {item['skill']}\nQuestion: {item['question']}\nExpected points:\n{points}"


def get_collection(api_key):
    """Load -> chunk -> embed -> store. Runs once, then stays in memory."""
    global _collection
    with _lock:
        if _collection is None:
            texts = [as_text(item) for item in BANK]      # one question = one chunk
            vectors = embed(texts, "RETRIEVAL_DOCUMENT", api_key)
            store = chromadb.EphemeralClient().get_or_create_collection(
                "question_bank", configuration={"hnsw": {"space": "cosine"}})
            store.upsert(ids=[i["id"] for i in BANK], documents=texts, embeddings=vectors,
                         metadatas=[{"skill": i["skill"], "level": i["level"]} for i in BANK])
            _collection = store
    return _collection


def pick(skill, level, used=()):
    """Choose the next main question: right skill, closest level, not used before."""
    choices = [i for i in BANK if i["skill"] == skill]
    fresh = [i for i in choices if i["id"] not in used]
    return min(fresh or choices, key=lambda i: abs(i["level"] - level))


def search(text, api_key=None, k=2):
    """Semantic search: find the notes closest in MEANING to the text."""
    if api_key:
        try:
            vector = embed([text], "RETRIEVAL_QUERY", api_key)
            found = get_collection(api_key).query(query_embeddings=vector, n_results=k)
            return [BY_ID[i] for i in found["ids"][0]]
        except AIError:
            pass
    return keyword_search(text, k)


def keyword_search(text, k=2):
    """Simple backup: count how many words are shared."""
    words = {w.strip(".,?()").lower() for w in text.split() if len(w) > 2 or w in ("C", "OS")}
    scored = [(len(words & set(as_text(i).lower().replace("?", "").split())), i) for i in BANK]
    scored.sort(key=lambda pair: -pair[0])
    return [item for count, item in scored[:k] if count]

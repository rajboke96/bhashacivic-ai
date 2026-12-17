import os
from typing import List
import requests
import numpy as np
from dotenv import load_dotenv

load_dotenv()

URL = os.getenv("PARAM_API_URL", "https://api-3cf4b59f.bharatgen.com/v1/embeddings")
MODEL = "param2-embedding"
_cache: dict[str, np.ndarray] = {}


def embed(text: str) -> np.ndarray:
    """Return the L2-normalized embedding vector for one string (cached, so repeats are free)."""
    if text in _cache:
        return _cache[text]

    api_key = os.environ.get("BHARATGEN_API_KEY")
    if not api_key:
        raise RuntimeError("BHARATGEN_API_KEY is missing from environment variables.")

    r = requests.post(
        URL,
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": MODEL, "input": text},
        timeout=60,
    )
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")

    vec = np.array(r.json()["data"][0]["embedding"], dtype=np.float32)
    norm = np.linalg.norm(vec)
    if norm > 0:
        vec = vec / norm

    _cache[text] = vec
    return vec


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    """Similarity of two vectors: ~1 = same meaning, lower = unrelated."""
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom > 0 else 0.0


def embed_batch(texts: List[str], batch_size: int = 32) -> np.ndarray:
    """Embeds a list of strings in batches for fast ingestion while populating _cache."""
    results: List[np.ndarray] = [None] * len(texts)  # type: ignore
    uncached_indices = [i for i, t in enumerate(texts) if t not in _cache]

    for i, t in enumerate(texts):
        if t in _cache:
            results[i] = _cache[t]

    if uncached_indices:
        api_key = os.environ.get("BHARATGEN_API_KEY")
        if not api_key:
            raise RuntimeError("BHARATGEN_API_KEY is missing from environment variables.")

        for start in range(0, len(uncached_indices), batch_size):
            chunk_idx = uncached_indices[start : start + batch_size]
            chunk_texts = [texts[i] for i in chunk_idx]

            r = requests.post(
                URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": MODEL, "input": chunk_texts},
                timeout=60,
            )
            if r.status_code != 200:
                raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")

            data = sorted(r.json()["data"], key=lambda x: x["index"])
            for idx, item in zip(chunk_idx, data):
                vec = np.array(item["embedding"], dtype=np.float32)
                norm = np.linalg.norm(vec)
                if norm > 0:
                    vec = vec / norm
                _cache[texts[idx]] = vec
                results[idx] = vec

    return np.vstack(results).astype(np.float32)

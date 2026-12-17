import numpy as np
from fastapi import APIRouter, HTTPException

from backend.database import get_connection, row_to_complaint
from backend.embeddings import embed
from backend.routing import load_vector_index
from backend.schemas import SemanticSearchRequest

router = APIRouter(prefix="/search", tags=["Semantic Search"])


@router.post("")
def semantic_search(payload: SemanticSearchRequest) -> dict:
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    q_vec = embed(query)
    vectors, ids = load_vector_index()
    if len(ids) == 0:
        return {"results": []}

    sims = vectors @ q_vec
    top_indices = np.argsort(sims)[::-1][: payload.top_k]

    conn = get_connection()
    results = []
    for idx in top_indices:
        cid = int(ids[idx])
        score = float(sims[idx])
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (cid,)).fetchone()
        if row:
            item = row_to_complaint(row)
            item["search_similarity"] = round(score, 4)
            results.append(item)
    conn.close()

    return {"results": results}

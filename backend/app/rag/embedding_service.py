from functools import lru_cache

import numpy as np

from sentence_transformers import SentenceTransformer


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:

    return SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )


def generate_embeddings(
    texts: list[str]
) -> np.ndarray:

    if not texts:
        raise ValueError("Text list cannot be empty.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        batch_size=32,
        normalize_embeddings=True,
        convert_to_numpy=True,
        show_progress_bar=False
    )

    return np.ascontiguousarray(
        embeddings,
        dtype=np.float32
    )
 
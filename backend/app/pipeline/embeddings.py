"""Text -> vector embedding for semantic search.

Uses Voyage AI (Anthropic's recommended embedding partner) since Claude's
Messages API does not itself expose an embeddings endpoint. Swap this module
if you'd rather run a local embedding model — nothing outside this file
depends on the provider.
"""

from functools import lru_cache

import voyageai

from app.core.config import get_settings


@lru_cache
def _client() -> voyageai.Client:
    return voyageai.Client()


def embed_text(text: str) -> list[float]:
    settings = get_settings()
    if not text.strip():
        return [0.0] * 1024
    result = _client().embed([text], model=settings.embedding_model, input_type="document")
    return result.embeddings[0]

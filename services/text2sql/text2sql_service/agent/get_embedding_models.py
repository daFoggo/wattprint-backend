from collections.abc import Sequence

import httpx
from wattprint_common.exceptions import (
    ServiceUnavailableError,
)

from text2sql_service.settings import OPENROUTER_PRIVACY, settings


class EmbeddingUnavailableError(ServiceUnavailableError):
    abstract = False
    code = "embedding_unavailable"
    message = "Không thể tạo embedding."


class OpenRouterEmbedding:
    def __init__(
        self,
        client: httpx.AsyncClient | None = None,
        model: str | None = None,
        dimensions: int | None = None,
    ) -> None:
        self.client = client or httpx.AsyncClient(timeout=60)
        self.model = model or settings.text2sql_embedding_model
        self.dimensions = dimensions or settings.text2sql_embedding_dimensions

    async def embed(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        if settings.openrouter_api_key is None:
            raise EmbeddingUnavailableError("Cần cấu hình OPENROUTER_API_KEY để tạo embedding.")
        try:
            response = await self.client.post(
                f"{settings.openrouter_base_url.rstrip('/')}/embeddings",
                headers={
                    "Authorization": f"Bearer {settings.openrouter_api_key.get_secret_value()}"
                },
                json={
                    "model": self.model,
                    "input": list(texts),
                    "dimensions": self.dimensions,
                    "provider": OPENROUTER_PRIVACY,
                },
            )
            response.raise_for_status()
            data = response.json()["data"]
            if len(data) != len(texts):
                raise ValueError("embedding count mismatch")
            vectors: list[list[float] | None] = [None] * len(texts)
            for item in data:
                index = item["index"]
                vector = item["embedding"]
                if (
                    not isinstance(index, int)
                    or not 0 <= index < len(texts)
                    or len(vector) != self.dimensions
                ):
                    raise ValueError("invalid embedding response")
                vectors[index] = vector
            if any(vector is None for vector in vectors):
                raise ValueError("missing embedding")
            return [vector for vector in vectors if vector is not None]
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as error:
            raise EmbeddingUnavailableError() from error

    async def close(self) -> None:
        await self.client.aclose()

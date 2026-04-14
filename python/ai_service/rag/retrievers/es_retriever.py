# python/ai_service/rag/retrievers/es_retriever.py
from elasticsearch import AsyncElasticsearch

from .base import BaseRetriever, Document


class ESRetriever(BaseRetriever):
    """Elasticsearch BM25 检索器"""

    def __init__(self, es_url: str, index: str = "ehs_documents"):
        self.client = AsyncElasticsearch(es_url)
        self.index = index

    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        response = await self.client.search(
            index=self.index,
            query={
                "multi_match": {
                    "query": query,
                    "fields": ["title^2", "content"],
                    "type": "best_fields"
                }
            },
            size=top_k
        )

        return [
            Document(
                id=hit["_id"],
                content=hit["_source"]["content"],
                score=hit["_score"],
                source="es"
            )
            for hit in response["hits"]["hits"]
        ]

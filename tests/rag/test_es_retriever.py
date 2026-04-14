# tests/rag/test_es_retriever.py
import pytest
from ai_service.rag.retrievers.es_retriever import ESRetriever


@pytest.mark.asyncio
async def test_es_search_returns_documents():
    retriever = ESRetriever("http://localhost:9200")
    results = await retriever.search("消防安全", top_k=5)
    assert len(results) > 0
    assert all(hasattr(doc, 'content') for doc in results)

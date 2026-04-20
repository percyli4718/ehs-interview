"""Tests for ESRetriever.search_with_boost() — weighted bool queries."""
import pytest
from unittest.mock import AsyncMock, patch

from ai_service.rag.retrievers.es_retriever import ESRetriever


class TestESSearchWithBoost:
    @pytest.mark.asyncio
    async def test_basic_boost(self):
        """Weighted bool query."""
        mock_client = AsyncMock()
        mock_client.search.return_value = {
            "hits": {
                "hits": [
                    {"_id": "doc1", "_source": {"content": "消防安全"}, "_score": 5.0},
                    {"_id": "doc2", "_source": {"content": "灭火器"}, "_score": 3.0},
                ]
            }
        }

        retriever = ESRetriever("http://localhost:9200")
        retriever._client = mock_client

        docs = await retriever.search_with_boost(
            user_query="消防安全检查",
            hazard_terms=["fire"],
            object_terms=["fire extinguisher"],
            hazard_boost=2.0,
            object_boost=1.5,
        )
        assert len(docs) == 2
        assert docs[0].source == "es"

    @pytest.mark.asyncio
    async def test_empty_terms(self):
        """Empty hazard and object terms: still sends query with user_query only."""
        mock_client = AsyncMock()
        mock_client.search.return_value = {"hits": {"hits": []}}

        retriever = ESRetriever("http://localhost:9200")
        retriever._client = mock_client

        docs = await retriever.search_with_boost(
            user_query="test",
            hazard_terms=[],
            object_terms=[],
        )
        assert docs == []
        mock_client.search.assert_called_once()

    @pytest.mark.asyncio
    async def test_custom_boost_values(self):
        """Custom boost values are passed to ES query."""
        mock_client = AsyncMock()
        mock_client.search.return_value = {"hits": {"hits": []}}

        retriever = ESRetriever("http://localhost:9200")
        retriever._client = mock_client

        await retriever.search_with_boost(
            user_query="test",
            hazard_terms=["h1"],
            object_terms=["o1"],
            hazard_boost=3.0,
            object_boost=2.0,
        )
        call_kwargs = mock_client.search.call_args.kwargs
        body = call_kwargs.get("query", {})
        should = body["bool"]["should"]
        assert should[1]["multi_match"]["boost"] == 3.0
        assert should[2]["multi_match"]["boost"] == 2.0

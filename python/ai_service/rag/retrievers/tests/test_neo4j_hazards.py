"""Tests for Neo4jRetriever.search_hazards() — graph traversal for hazard entities."""
import pytest
from unittest.mock import MagicMock, AsyncMock

from ai_service.rag.retrievers.neo4j_retriever import Neo4jRetriever


class AsyncIterator:
    """Helper to make records iterable in async for loops."""
    def __init__(self, records):
        self._records = iter(records)

    def __aiter__(self):
        return self

    async def __anext__(self):
        try:
            return next(self._records)
        except StopIteration:
            raise StopAsyncIteration


def _make_mock_driver(records):
    """Create a mock Neo4j driver."""
    mock_session = MagicMock()
    mock_session.run = AsyncMock(return_value=AsyncIterator(records))
    mock_session.__aenter__ = AsyncMock(return_value=mock_session)
    mock_session.__aexit__ = AsyncMock(return_value=False)

    mock_driver = MagicMock()
    mock_driver.session.return_value = mock_session

    return mock_driver


class TestNeo4jSearchHazards:
    @pytest.mark.asyncio
    async def test_single_hazard(self):
        """Single hazard graph traversal."""
        records = [
            {"id": "equip-extinguisher", "content": "灭火器", "score": 1.0},
            {"id": "proc-fire-emergency", "content": "火灾应急预案", "score": 1.0},
        ]
        mock_driver = _make_mock_driver(records)

        retriever = Neo4jRetriever()
        retriever._driver = mock_driver

        docs = await retriever.search_hazards(["fire"], depth=3)
        assert len(docs) == 2
        assert docs[0].source == "neo4j"

    @pytest.mark.asyncio
    async def test_empty_hazards(self):
        """Empty hazard list returns empty results."""
        retriever = Neo4jRetriever()
        docs = await retriever.search_hazards([])
        assert docs == []

    @pytest.mark.asyncio
    async def test_dedup_before_query(self):
        """Duplicate hazards are deduplicated before sending query."""
        records = [
            {"id": "equip-extinguisher", "content": "灭火器", "score": 1.0},
        ]
        mock_driver = _make_mock_driver(records)

        retriever = Neo4jRetriever()
        retriever._driver = mock_driver

        await retriever.search_hazards(["fire", "fire", "smoke"])
        mock_session = mock_driver.session.return_value
        call_kwargs = mock_session.run.call_args.kwargs
        hazards = call_kwargs.get("hazards")
        assert hazards.count("fire") == 1

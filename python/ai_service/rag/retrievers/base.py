# python/ai_service/rag/retrievers/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class Document:
    """检索文档"""
    id: str
    content: str
    score: float
    source: str  # "es", "milvus", "neo4j"


class BaseRetriever(ABC):
    """检索器抽象基类"""

    @abstractmethod
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        """检索文档"""
        pass

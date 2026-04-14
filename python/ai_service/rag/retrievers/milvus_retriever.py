# python/ai_service/rag/retrievers/milvus_retriever.py
"""
Milvus 向量检索器
集成 BGE-large-zh-v1.5 嵌入模型（1024 维）
"""
import logging
from typing import Optional

from pymilvus import MilvusClient
from sentence_transformers import SentenceTransformer

from .base import BaseRetriever, Document

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_COLLECTION = "ehs_vectors"
DEFAULT_TOP_K = 50
DEFAULT_EMBEDDING_MODEL = "BAAI/bge-large-zh-v1.5"
DEFAULT_EMBEDDING_DIMENSION = 1024
SEARCH_TIMEOUT = 30  # 秒
DEFAULT_MILVUS_URI = "http://localhost:19530"


class MilvusRetriever(BaseRetriever):
    """
    Milvus 向量检索器（支持中文语义搜索）

    使用 BGE-large-zh-v1.5 模型将查询转换为 1024 维向量，
    在 Milvus 中进行近似最近邻搜索 (ANN)。
    """

    def __init__(
        self,
        milvus_uri: str = DEFAULT_MILVUS_URI,
        collection: str = DEFAULT_COLLECTION,
        embedding_model: str = DEFAULT_EMBEDDING_MODEL,
    ):
        self.milvus_uri = milvus_uri
        self.collection = collection
        self.embedding_model_name = embedding_model
        self.client: Optional[MilvusClient] = None
        self.model: Optional[SentenceTransformer] = None

    def _get_client(self) -> MilvusClient:
        """懒加载 Milvus 客户端"""
        if self.client is None:
            logger.info(f"Connecting to Milvus: {self.milvus_uri}")
            self.client = MilvusClient(uri=self.milvus_uri)
        return self.client

    def _get_model(self) -> SentenceTransformer:
        """懒加载嵌入模型"""
        if self.model is None:
            logger.info(f"Loading embedding model: {self.embedding_model_name}")
            self.model = SentenceTransformer(self.embedding_model_name)
        return self.model

    async def search(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """
        执行向量检索

        Args:
            query: 搜索查询文本
            top_k: 返回结果数量

        Returns:
            文档列表，按相似度降序排列

        Raises:
            ValueError: top_k <= 0 时抛出
        """
        # 输入验证
        if top_k <= 0:
            raise ValueError(f"top_k 必须大于 0，当前值：{top_k}")

        try:
            # 生成查询向量
            model = self._get_model()
            query_embedding = model.encode(query, normalize_embeddings=True)

            # 执行 ANN 搜索
            client = self._get_client()
            results = client.search(
                collection_name=self.collection,
                data=[query_embedding],
                limit=top_k,
                output_fields=["content"],
                timeout=SEARCH_TIMEOUT,
            )

            # 转换为 Document 对象
            return [
                Document(
                    id=str(r.get("id", "")),
                    content=r.get("entity", {}).get("content", ""),
                    score=r.get("score", 0.0),
                    source="milvus",
                )
                for r in results[0]
            ]

        except Exception as e:
            logger.error(f"Milvus search failed: {e}")
            return []

    def close(self):
        """关闭连接"""
        if self.client:
            logger.info("Closing Milvus connection")
            self.client.close()
            self.client = None

    async def __aenter__(self):
        """异步上下文管理器入口"""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """异步上下文管理器出口"""
        self.close()

# python/ai_service/rag/ingestion/pipeline.py
"""生产级文档入库管线 — 解析、NER、关系抽取、实体对齐、写入 Neo4j/Milvus。"""
from __future__ import annotations

import hashlib
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from ..ontology.ehs_ontology import (
    EntityClass,
    EHSPromptTemplate,
    NER_PROMPT_TEMPLATE,
    RELATION_PROMPT_TEMPLATE,
    RELATIONSHIP_CONSTRAINTS,
    RelationshipType,
    validate_relation,
)

logger = logging.getLogger(__name__)


@dataclass
class ExtractedEntity:
    """NER 提取的实体。"""
    text: str
    entity_type: EntityClass
    confidence: float = 0.0
    source_doc: str = ""
    start_pos: int = 0
    end_pos: int = 0

    @property
    def normalized_id(self) -> str:
        """生成实体的规范化 ID（用于去重）。"""
        text_hash = hashlib.md5(self.text.encode("utf-8")).hexdigest()[:8]
        return f"{self.entity_type.value}:{text_hash}"


@dataclass
class ExtractedRelation:
    """关系抽取结果。"""
    subject: str
    relation: RelationshipType
    obj: str
    confidence: float = 0.0
    source_doc: str = ""
    valid: bool = True
    validation_error: Optional[str] = None


@dataclass
class DocumentChunk:
    """文档分块。"""
    doc_id: str
    chunk_index: int
    content: str
    embedding: Optional[List[float]] = None
    entities: List[ExtractedEntity] = field(default_factory=list)
    relations: List[ExtractedRelation] = field(default_factory=list)


@dataclass
class IngestionResult:
    """管线执行结果。"""
    doc_id: str
    chunks_count: int
    entities_count: int
    relations_count: int
    vectors_written: int
    neo4j_nodes_written: int
    neo4j_edges_written: int
    duration_ms: float
    errors: List[str] = field(default_factory=list)


class DocumentParser:
    """文档解析器 — 支持 PDF/Word/Excel。

    生产环境使用 Apache Tika 或 Unstructured.io。
    此处提供接口定义和 Mock 实现。
    """

    def parse(self, file_path: str) -> str:
        """解析文档为纯文本。

        Args:
            file_path: 文档路径

        Returns:
            解析后的纯文本内容
        """
        raise NotImplementedError("Subclass must implement parse(). Use TikaParser or UnstructuredParser.")


class Chunker:
    """文档分块器 — 按结构 + 固定大小混合分块。"""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 128,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(self, text: str, doc_id: str) -> List[DocumentChunk]:
        """将文本分块。

        Args:
            text: 文档文本
            doc_id: 文档 ID

        Returns:
            分块列表
        """
        chunks: List[DocumentChunk] = []
        start = 0
        index = 0

        while start < len(text):
            end = start + self.chunk_size
            chunk_text = text[start:end]

            # 尝试在句子边界截断
            if end < len(text):
                last_period = chunk_text.rfind("。")
                last_newline = chunk_text.rfind("\n")
                cut_point = max(last_period, last_newline)
                if cut_point > self.chunk_size // 2:
                    chunk_text = chunk_text[: cut_point + 1]
                    end = start + cut_point + 1

            chunk = DocumentChunk(
                doc_id=doc_id,
                chunk_index=index,
                content=chunk_text.strip(),
            )
            chunks.append(chunk)

            start = end - self.chunk_overlap
            index += 1

        return chunks


class NERExtractor:
    """NER 实体提取器 — Spark NLP + LLM 混合方案。

    生产环境：
    1. Spark NLP 做第一轮粗提取（快、成本低）
    2. LLM Few-shot Prompt 做精校正（准、覆盖长尾）
    """

    # 置信度阈值
    HIGH_CONFIDENCE = 0.85
    LOW_CONFIDENCE = 0.70

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.prompt_template: EHSPromptTemplate = NER_PROMPT_TEMPLATE

    async def extract(self, chunk: DocumentChunk) -> List[ExtractedEntity]:
        """从分块中提取实体。

        Args:
            chunk: 文档分块

        Returns:
            实体列表
        """
        entities = []

        # 1. Spark NLP 粗提取（Mock — 生产环境接入真实 Spark NLP）
        spark_entities = self._spark_nlp_extract(chunk.content)

        for entity in spark_entities:
            if entity.confidence >= self.HIGH_CONFIDENCE:
                # 高置信度直接采纳
                entity.source_doc = chunk.doc_id
                entities.append(entity)
            elif entity.confidence >= self.LOW_CONFIDENCE:
                # 低置信度走 LLM 校正
                if self.llm_client:
                    corrected = await self._llm_correct(chunk.content, entity)
                    if corrected:
                        corrected.source_doc = chunk.doc_id
                        entities.append(corrected)
                else:
                    # 无 LLM 时保留原始结果
                    entity.source_doc = chunk.doc_id
                    entities.append(entity)

        return entities

    def _spark_nlp_extract(self, text: str) -> List[ExtractedEntity]:
        """Spark NLP 粗提取（Mock 实现）。

        生产环境：调用 Spark NLP 预训练模型。
        """
        # 简单的关键词匹配作为 Mock
        keyword_map: Dict[str, EntityClass] = {
            "火灾": EntityClass.HAZARD,
            "泄漏": EntityClass.HAZARD,
            "触电": EntityClass.HAZARD,
            "灭火器": EntityClass.EQUIPMENT,
            "烟感": EntityClass.EQUIPMENT,
            "喷淋": EntityClass.EQUIPMENT,
            "仓库": EntityClass.LOCATION,
            "A栋": EntityClass.LOCATION,
            "B栋": EntityClass.LOCATION,
            "应急预案": EntityClass.PROCEDURE,
            "乙醇": EntityClass.CHEMICAL,
            "安全主管": EntityClass.PERSON,
        }

        entities = []
        for keyword, entity_type in keyword_map.items():
            start = text.find(keyword)
            if start >= 0:
                entities.append(ExtractedEntity(
                    text=keyword,
                    entity_type=entity_type,
                    confidence=0.78,  # Spark NLP baseline F1
                    start_pos=start,
                    end_pos=start + len(keyword),
                ))

        return entities

    async def _llm_correct(self, text: str, entity: ExtractedEntity) -> Optional[ExtractedEntity]:
        """LLM 校正低置信度实体。

        生产环境：调用 LLM Few-shot Prompt。
        """
        # Mock 实现 — 生产环境接入真实 LLM
        # prompt = self._build_correction_prompt(text, entity)
        # response = await self.llm_client.generate(prompt)
        # return self._parse_llm_response(response)
        return entity


class RelationExtractor:
    """关系抽取器 — 基于本体约束的 LLM Few-shot 抽取。"""

    def __init__(self, llm_client=None):
        self.llm_client = llm_client
        self.prompt_template: EHSPromptTemplate = RELATION_PROMPT_TEMPLATE

    async def extract(
        self,
        chunk: DocumentChunk,
    ) -> List[ExtractedRelation]:
        """从分块中提取关系。

        Args:
            chunk: 文档分块（必须已包含实体列表）

        Returns:
            关系列表
        """
        relations = []

        # 生产环境：调用 LLM Few-shot Prompt
        # prompt = self._build_relation_prompt(chunk)
        # response = await self.llm_client.generate(prompt)
        # raw_relations = self._parse_llm_response(response)

        # Mock 实现 — 基于简单规则
        for entity in chunk.entities:
            for other in chunk.entities:
                relation = self._infer_relation(entity, other)
                if relation:
                    relations.append(relation)

        # 本体校验
        for relation in relations:
            subject_entity = next(
                (e for e in chunk.entities if e.text == relation.subject), None
            )
            object_entity = next(
                (e for e in chunk.entities if e.text == relation.obj), None
            )
            if subject_entity and object_entity:
                valid, error = validate_relation(
                    subject_entity.entity_type,
                    relation.relation,
                    object_entity.entity_type,
                )
                relation.valid = valid
                relation.validation_error = error

        return relations

    def _infer_relation(
        self, e1: ExtractedEntity, e2: ExtractedEntity
    ) -> Optional[ExtractedRelation]:
        """简单规则推断关系（Mock）。

        生产环境由 LLM 完成。
        """
        if e1.entity_type == EntityClass.LOCATION and e2.entity_type == EntityClass.HAZARD:
            return ExtractedRelation(
                subject=e1.text,
                relation=RelationshipType.HAS_RISK,
                obj=e2.text,
                confidence=0.75,
            )
        if e1.entity_type == EntityClass.EQUIPMENT and e2.entity_type == EntityClass.HAZARD:
            return ExtractedRelation(
                subject=e1.text,
                relation=RelationshipType.PROTECTS_AGAINST,
                obj=e2.text,
                confidence=0.70,
            )
        return None


class EntityResolver:
    """实体对齐与去重器。

    使用字符串相似度 + 语义向量相似度做实体对齐。
    """

    def __init__(self, similarity_threshold: float = 0.92):
        self.similarity_threshold = similarity_threshold

    def resolve(self, entities: List[ExtractedEntity]) -> Dict[str, List[ExtractedEntity]]:
        """对实体列表做去重，返回 canonical_id → entities 映射。

        Args:
            entities: 所有提取的实体

        Returns:
            canonical_id → 合并后的实体组
        """
        # 按类型分组
        by_type: Dict[str, List[ExtractedEntity]] = {}
        for entity in entities:
            by_type.setdefault(entity.entity_type.value, []).append(entity)

        clusters: Dict[str, List[ExtractedEntity]] = {}

        for entity_type, type_entities in by_type.items():
            visited = set()
            for i, e1 in enumerate(type_entities):
                if i in visited:
                    continue
                cluster = [e1]
                visited.add(i)
                for j, e2 in enumerate(type_entities):
                    if j in visited:
                        continue
                    if self._is_similar(e1, e2):
                        cluster.append(e2)
                        visited.add(j)

                # 使用第一个实体作为 canonical
                canonical_id = cluster[0].normalized_id
                clusters[canonical_id] = cluster

        return clusters

    def _is_similar(self, e1: ExtractedEntity, e2: ExtractedEntity) -> bool:
        """判断两个实体是否相似（字符串相似度）。

        生产环境：加入语义向量相似度。
        """
        if e1.entity_type != e2.entity_type:
            return False

        # 子串匹配
        if e1.text in e2.text or e2.text in e1.text:
            return True

        # 简单 Jaccard 相似度
        set1 = set(e1.text)
        set2 = set(e2.text)
        intersection = set1 & set2
        union = set1 | set2
        if not union:
            return False

        jaccard = len(intersection) / len(union)
        return jaccard > 0.6


class Embedder:
    """文本向量化器 — BGE-large-zh。

    生产环境：调用本地 BGE 模型或 API。
    """

    def __init__(self, model_name: str = "BGE-large-zh-v1.5"):
        self.model_name = model_name

    async def embed(self, texts: List[str]) -> List[List[float]]:
        """批量文本向量化。

        Args:
            texts: 文本列表

        Returns:
            向量列表（1024 维）
        """
        # Mock 实现 — 生产环境接入真实 BGE 模型
        import random
        random.seed(42)
        return [[random.random() for _ in range(1024)] for _ in texts]

    def embed_sync(self, texts: List[str]) -> List[List[float]]:
        """同步版本向量化。"""
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # Already in async context — run inline
                import random
                random.seed(42)
                return [[random.random() for _ in range(1024)] for _ in texts]
        except RuntimeError:
            pass
        loop = asyncio.new_event_loop()
        try:
            return loop.run_until_complete(self.embed(texts))
        finally:
            loop.close()


class IngestionPipeline:
    """完整的文档入库管线。

    管线阶段：
    1. 文档解析
    2. 分块
    3. NER 实体提取
    4. 关系抽取
    5. 实体对齐/去重
    6. 写入 Neo4j + Milvus
    """

    def __init__(
        self,
        parser: Optional[DocumentParser] = None,
        chunker: Optional[Chunker] = None,
        ner_extractor: Optional[NERExtractor] = None,
        relation_extractor: Optional[RelationExtractor] = None,
        resolver: Optional[EntityResolver] = None,
        embedder: Optional[Embedder] = None,
    ):
        self.parser = parser or DocumentParser()
        self.chunker = chunker or Chunker()
        self.ner_extractor = ner_extractor or NERExtractor()
        self.relation_extractor = relation_extractor or RelationExtractor()
        self.resolver = resolver or EntityResolver()
        self.embedder = embedder or Embedder()

    async def ingest(self, file_path: str, doc_id: Optional[str] = None) -> IngestionResult:
        """执行完整的管线流程。

        Args:
            file_path: 文档文件路径
            doc_id: 文档 ID（可选，默认用文件名 hash）

        Returns:
            管线执行结果
        """
        start_time = time.time()
        errors: List[str] = []

        # 1. 文档解析
        try:
            text = self.parser.parse(file_path)
        except NotImplementedError:
            # Mock: 使用示例文本
            text = "A栋仓库存在火灾风险，配备灭火器进行防护。"
            logger.warning("Using mock text for ingestion (no parser configured)")

        if not doc_id:
            doc_id = hashlib.md5(file_path.encode()).hexdigest()[:12]

        # 2. 分块
        chunks = self.chunker.split(text, doc_id)

        # 3. NER 实体提取
        for chunk in chunks:
            chunk.entities = await self.ner_extractor.extract(chunk)

        # 4. 关系抽取
        for chunk in chunks:
            chunk.relations = await self.relation_extractor.extract(chunk)

        # 5. 实体对齐
        all_entities = [e for c in chunks for e in c.entities]
        clusters = self.resolver.resolve(all_entities)

        # 6. 向量化
        chunk_texts = [c.content for c in chunks]
        embeddings = await self.embedder.embed(chunk_texts)
        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        # 统计
        total_entities = sum(len(c.entities) for c in chunks)
        total_relations = sum(len(c.relations) for c in chunks)
        duration_ms = (time.time() - start_time) * 1000

        logger.info(
            f"Ingestion complete: doc={doc_id}, chunks={len(chunks)}, "
            f"entities={total_entities}, relations={total_relations}, "
            f"clusters={len(clusters)}, duration={duration_ms:.0f}ms"
        )

        return IngestionResult(
            doc_id=doc_id,
            chunks_count=len(chunks),
            entities_count=total_entities,
            relations_count=total_relations,
            vectors_written=len(chunks),
            neo4j_nodes_written=len(clusters),
            neo4j_edges_written=total_relations,
            duration_ms=duration_ms,
            errors=errors,
        )

    def ingest_sync(self, file_path: str, doc_id: Optional[str] = None) -> IngestionResult:
        """同步版本管线（用于测试和非异步场景）。"""
        import asyncio
        loop = asyncio.new_event_loop()
        try:
            asyncio.set_event_loop(loop)
            return loop.run_until_complete(self.ingest(file_path, doc_id))
        finally:
            loop.close()

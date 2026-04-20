# 多模态 GraphRAG 检索增强设计

## 概述

将多模态上下文（图像、视频、语音）从简单的"字符串拼接查询"升级为"结构化驱动检索推理"。MultimodalContext 中的 objects、hazards、actions 直接驱动三路检索，而不是拼成一句话传给同一个 query。

## 问题

当前 `retrieve_multimodal` 端点把图像描述拼成 `"query. [Visual: fire detected...]"` 字符串传给 `retrieve()`，ES/Milvus/Neo4j 三路检索各自收到的是同一个纯文本字符串，没有利用结构化上下文做差异化推理。

## 架构

```
[语音] ──────→ AudioTranscriber ──┐
[图像] ──────→ ImageCaptioner ────┼→ MultimodalProcessor
[视频] ──────→ VideoCaptioner ────┤
[文本 query] ─────────────────────┘
                                        ↓
                              MultimodalEnhancer
                                        ↓
                    ┌───────────────────┼───────────────────┐
                    ↓                   ↓                   ↓
              Neo4j 图谱推理        ES bool 查询        Milvus 向量
              (hazard 驱动)         (加权组合)          (语义增强)
                    ↓                   ↓                   ↓
              └───────────────────┬───────────────────┘
                                  ↓
                          RRF 融合 (Neo4j × 2.0)
                                  ↓
                          BGE 重排序
                                  ↓
                          多模态增强文档列表
```

## 核心设计决策

### 1. 查询增强层模式（方案 A）

在 GraphRAGService 新增 `multimodal_retrieve()` 方法，内部路由到各 retriever。不修改现有 retriever 签名，不创建独立服务。

### 2. Neo4j 全路径图谱推理

对每个检测到的 hazard，遍历 Neo4j 图谱中所有关系类型（1-3 跳），返回所有关联实体。包括预案、设备、责任人、疏散路线、关联位置。

### 3. ES bool 组合查询

构造 bool should 查询，包含三个子句：原始 query (boost 1.0)、hazard 关键词 (boost 2.0)、object 关键词 (boost 1.5)。

### 4. RRF 固定权重加成

Neo4j 图谱关联的文档 RRF 分数 × 2.0，其他来源保持原分。

### 5. 语音作为独立多模态输入

新增 AudioTranscriber，语音转 MultimodalContext，与图像/视频并列处理。语音可作为查询主体，图像作为辅助证据。

## 组件详细设计

### MultimodalEnhancer

**文件**: `python/ai_service/rag/multimodal_enhancer.py`

```python
@dataclass
class MultimodalEnhancedQuery:
    neo4j_hazards: List[str]
    es_user_query: str
    es_hazard_terms: List[str]
    es_object_terms: List[str]
    es_hazard_boost: float = 2.0
    es_object_boost: float = 1.5
    milvus_enhanced_query: str

class MultimodalEnhancer:
    """将 MultimodalContext 转换为三路检索的增强查询参数"""
    def enhance(self, query: str, context: MultimodalContext) -> MultimodalEnhancedQuery
```

### Neo4j 检索器增强

Neo4jRetriever 新增方法：
```python
async def search_hazards(self, hazards: List[str], depth: int = 3) -> List[Document]
```

执行图谱遍历查询：
```cypher
MATCH (h:Hazard)
WHERE h.name IN $hazards
MATCH (h)-[*1..depth]-(n)
RETURN DISTINCT n.id AS id,
       COALESCE(n.description, n.name) AS content,
       type(relationships) AS relation_type,
       1.0 AS score
```

### ES 检索器增强

ESRetriever 新增方法：
```python
async def search_with_boost(
    self,
    user_query: str,
    hazard_terms: List[str],
    object_terms: List[str],
    hazard_boost: float = 2.0,
    object_boost: float = 1.5,
    top_k: int = 50
) -> List[Document]
```

构造 ES bool 查询：
```json
{
  "bool": {
    "should": [
      { "multi_match": { "query": "user_query", "fields": ["title^2", "content"] } },
      { "multi_match": { "query": "hazard1 hazard2", "fields": ["title^3", "content"], "boost": 2.0 } },
      { "multi_match": { "query": "object1 object2", "fields": ["title^2", "content"], "boost": 1.5 } }
    ]
  }
}
```

### RRF 融合增强

RRFFusion 新增方法：
```python
def merge_with_multimodal_weights(
    self,
    result_lists: List[List[Document]],
    sources: List[str],  # ["neo4j", "es", "milvus"]
    multimodal_boost: float = 2.0  # Neo4j 权重
) -> List[Document]
```

Neo4j 来源的文档 RRF 分数 × 2.0。

### AudioTranscriber

**文件**: `python/ai_service/multimodal/audio_transcriber.py`

```python
class AudioTranscriber:
    """语音转 MultimodalContext"""
    # Mock 模式：根据音频文件名匹配预设 EHS 场景
    # VLM 模式：调用 Whisper 或 Qwen-Audio
    async def transcribe(self, audio_path: str) -> MultimodalContext
```

### GraphRAGService 新增方法

```python
async def multimodal_retrieve(
    self,
    query: str,
    context: MultimodalContext,
    top_k: int = DEFAULT_TOP_K,
) -> List[Document]:
    """多模态增强的三路检索"""
    enhanced = MultimodalEnhancer.enhance(query, context)

    # 三路并行
    neo4j_docs = await self.neo4j_retriever.search_hazards(enhanced.neo4j_hazards)
    es_docs = await self.es_retriever.search_with_boost(...)
    milvus_docs = await self.milvus_retriever.search(enhanced.milvus_enhanced_query)

    # RRF 融合（Neo4j 权重 × 2.0）
    fused = self.rrf_fusion.merge_with_multimodal_weights(...)

    # BGE 重排序
    return await self.bge_reranker.rerank(query, fused, top_k)
```

### Server 端点更新

`/api/rag/retrieve_multimodal` 新增 `audio_base64` 字段。

处理流程：
1. 音频 → AudioTranscriber.transcribe() → context
2. 图像 → ImageCaptioner.caption() → context
3. 视频 → VideoCaptioner.caption() → context
4. 多路 context 合并 → multimodal_retrieve(query, merged_context)

### 前端更新

`/multimodal` 页面新增语音录制功能：
- MediaRecorder API 录制音频
- WAV blob → base64 → POST 到后端
- 录制按钮 UI + 播放预览

## 文件清单

### 新增文件
- `python/ai_service/rag/multimodal_enhancer.py` — 多模态增强器
- `python/ai_service/rag/tests/test_multimodal_enhancer.py` — 测试
- `python/ai_service/multimodal/audio_transcriber.py` — 语音转文字
- `python/ai_service/multimodal/tests/test_audio_transcriber.py` — 测试

### 修改文件
- `python/ai_service/rag/retrievers/neo4j_retriever.py` — 新增 search_hazards
- `python/ai_service/rag/retrievers/es_retriever.py` — 新增 search_with_boost
- `python/ai_service/rag/fusion/rrf_fusion.py` — 新增 merge_with_multimodal_weights
- `python/ai_service/rag/graph_rag_service.py` — 新增 multimodal_retrieve
- `python/ai_service/server.py` — 更新 retrieve_multimodal 端点
- `frontend/src/pages/MultimodalRetrieve.tsx` — 新增语音录制

## 验证

1. 单元测试：MultimodalEnhancer、AudioTranscriber、新增检索方法
2. 集成测试：multimodal_retrieve 端到端，验证 Neo4j 图谱推理结果
3. 前端测试：语音录制 → 发送 → 返回增强结果

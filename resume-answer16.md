# AI 大模型应用工程师面试 Q&A（第二部分：GraphRAG 生产级管线）

## 使用说明

本 Q&A 文档采用 **STAR 法则** 编写，聚焦 GraphRAG 生产级管线深度问题。

---

# 四、GraphRAG 生产级管线深度问题

## Q6: 你们 GraphRAG 的知识图谱是如何构建的？人工标注还是自动化管线？

**考察点**：候选人是否有真实生产级图谱构建经验，是否理解从非结构化数据到知识图谱的完整链路

**回答模板（STAR 法则）**：

**S - 情境**：
> EHS 领域涉及大量非结构化文档：安全管理制度、应急预案、设备说明书、事故报告等，总计约 2 万份文档、500 万+ tokens。如果靠人工标注实体和关系，一个 5 人团队至少需要 3 个月，而且一致性无法保证。

**T - 任务**：
> 我需要设计一套自动化管线，能够从非结构化文档中自动提取实体（Hazard、Equipment、Location 等）和关系（MITIGATES、DETECTS、RESPONDS_TO 等），并构建可查询的知识图谱，同时保证实体对齐和去重。

**A - 行动**：

我们设计了一条六阶段生产管线：

```
非结构化文档
    │
    ▼
┌─────────────────┐
│ 1. 文档解析      │  Apache Tika / Unstructured.io
│   (PDF/Word/Excel)│
└────────┬────────┘
         ▼
┌─────────────────┐
│ 2. 分块 & 清洗    │  LangChain RecursiveCharacterTextSplitter
│                  │  512 tokens / 128 overlap
└────────┬────────┘
         ▼
┌─────────────────┐
│ 3. NER 实体抽取  │  Spark NLP + LLM Few-shot
│   (命名实体识别)  │  10 种实体类型
└────────┬────────┘
         ▼
┌─────────────────┐
│ 4. 关系抽取       │  LLM Prompt (Few-shot + 本体约束)
│   (Relationship)  │  8 种关系类型
└────────┬────────┘
         ▼
┌─────────────────┐
│ 5. 实体对齐/去重  │  Neo4j GDS + APOC (相似度匹配 + MERGE)
│   (Entity Resolve)│
└────────┬────────┘
         ▼
┌─────────────────┐
│ 6. 写入 Neo4j    │  Batch MERGE (幂等写入)
│                  │  向量化同步写入 Milvus
└─────────────────┘
```

**各阶段详细说明**：

**阶段 1：文档解析**
- 使用 Apache Tika 处理 PDF/Word/Excel 等格式
- 保留文档结构信息（标题层级、表格、列表）
- 扫描件 PDF 走 OCR 管线（PaddleOCR → Tika）
- 单文档解析时间：< 2s

**阶段 2：分块与清洗**
- 优先按文档结构分块（标题/章节作为自然边界）
- 固定大小兜底：512 tokens，重叠 128 tokens
- 清洗 HTML 标签、页眉页脚、特殊字符

**阶段 3：NER 实体抽取（核心）**
- 我们采用 **Spark NLP + LLM 混合方案**：
  - Spark NLP 预训练模型做第一轮粗提取（快、成本低）
  - LLM Few-shot Prompt 做精校正（准、覆盖长尾）
- 定义 **10 种 EHS 实体类型**：
  - `Hazard`（危险源）：火灾、化学品泄漏、触电
  - `Equipment`（设备）：灭火器、烟感器、喷淋系统
  - `Location`（位置）：A栋仓库、3楼、东门
  - `Person`（人员角色）：安全主管、消防队长、值班员
  - `Procedure`（预案/规程）：火灾应急预案、疏散流程
  - `Chemical`（化学品）：乙醇、丙酮、液氨
  - `RiskLevel`（风险等级）：一级、二级、三级
  - `AssemblyPoint`（集合点）：东门广场、南门停车场
  - `Regulation`（法规标准）：消防法、GB 50016
  - `Event`（事故事件）：2024年3月A栋火情
- Spark NLP 提取 F1 约 0.78，LLM 校正后提升到 0.91
- 人工抽检校正：置信度 0.7-0.85 区间的实体交人工审核

**阶段 4：关系抽取**
- 基于本体论定义的 8 种关系类型，用 LLM Few-shot Prompt 抽取：
  - `MITIGATES`（缓解）：Procedure → Hazard
  - `DETECTS`（检测）：Equipment → Hazard
  - `PROTECTS_AGAINST`（防护）：Equipment → Hazard
  - `HAS_RISK`（存在风险）：Location → Hazard
  - `EVACUATES_TO`（疏散到）：Location → AssemblyPoint
  - `LEADS_TO`（导致）：Hazard → Hazard（连锁反应）
  - `RESPONDS_TO`（响应）：Person → Event
  - `MANAGES`（管理）：Person → Location
- Prompt 中加入本体约束（如 MITIGATES 的主体必须是 Procedure，客体必须是 Hazard）
- 关系抽取准确率约 0.86

**阶段 5：实体对齐与去重**
- 这是管线中最关键也最容易被忽视的环节
- 同一实体在不同文档中可能有不同表述：
  - "B栋仓库" = "B栋" = "Building B" = "仓库B"
  - "灭火器" = "干粉灭火器" = "Fire Extinguisher"
- 解决方案：
  1. 字符串相似度（Levenshtein / Jaro-Winkler）
  2. 语义向量相似度（BGE 向量 cosine similarity > 0.92）
  3. Neo4j GDS Similarity 算法做聚类
  4. APOC 的 `apoc.refactor.mergeNodes` 合并重复节点
- 去重后实体减少约 35%

**阶段 6：幂等写入**
- 使用 Neo4j `MERGE` 语句（create-if-not-exists, update-if-exists）
- 批次写入：每批 500 条，避免单次事务过大
- 同时写入 Milvus 向量库（BGE-large-zh 1024 维）
- 写入失败自动重试 3 次

**R - 结果**：
> - 图谱规模：**85 万+ 实体，420 万+ 关系**
> - 自动化率：**92%**（仅 8% 需人工抽检）
> - 实体识别 F1：**0.91**（Spark NLP 0.78 → LLM 校正 0.91）
> - 关系抽取准确率：**0.86**
> - 构建速度：**2 万文档 18 小时完成**（Ray 分布式）
> - 人工成本：**减少 80%**（相比纯人工标注）

**追问准备**：

**Q: 为什么不直接用 LLM 做 NER？为什么要 Spark NLP + LLM 混合？**
> "纯 LLM 方案成本太高。2 万文档、500 万 tokens，如果全走 LLM，按每 token 0.03 元算，光 NER 就要 15 万元。Spark NLP 本地部署零 API 成本，虽然 F1 低一些（0.78），但能做第一轮粗筛。LLM 只用来校正置信度低的边界情况，成本降到原来的 1/5。"

**Q: 实体对齐怎么保证不误合并两个不同的实体？**
> "设置了严格的阈值：字符串相似度 > 0.85 且语义相似度 > 0.92 才自动合并。两个条件都满足才触发，避免误合并。置信度 0.7-0.85 的走人工审核。我们还加了反向验证：合并后的实体必须满足本体约束（比如不能把一个 Location 和一个 Equipment 合并）。"

---

## Q7: 图谱本体论（Ontology）是如何设计的？为什么需要本体论？

**考察点**：候选人是否理解知识图谱的顶层设计能力，而非简单"用 LLM 提取实体关系"

**回答模板**：

> 本体论是知识图谱的"骨架"——它定义了图谱中有哪些概念类型（Classes）、关系类型（Relationships）以及它们之间的约束规则。没有本体论，图谱就是一堆散乱的节点和边，无法做推理。

**我们的 EHS 本体论设计**：

### 1. 核心类（Classes）

```
EHS Ontology (简化版)
├── Hazard (危险源)
│   ├── Fire (火灾)
│   ├── ChemicalLeak (化学品泄漏)
│   ├── ElectricShock (触电)
│   └── Fall (高处坠落)
├── Equipment (设备)
│   ├── DetectionDevice (检测设备)
│   ├── ProtectionDevice (防护设备)
│   └── ResponseDevice (响应设备)
├── Location (位置)
│   ├── Building (建筑)
│   ├── Floor (楼层)
│   └── Zone (区域)
├── Person (人员角色)
│   ├── SafetyManager (安全主管)
│   ├── FireChief (消防队长)
│   └── Operator (值班员)
├── Procedure (预案/规程)
│   ├── EmergencyPlan (应急预案)
│   └── SOP (标准操作程序)
├── Chemical (化学品)
├── RiskLevel (风险等级)
├── AssemblyPoint (集合点)
├── Regulation (法规标准)
└── Event (事故事件)
```

### 2. 关系类型（Relationships）+ 约束

| 关系 | 主体(Domain) | 客体(Range) | 示例 | 基数约束 |
|------|-------------|------------|------|---------|
| `MITIGATES` | Procedure | Hazard | 火灾预案 → 火灾 | 1:N |
| `DETECTS` | Equipment(Detection) | Hazard | 烟感器 → 火灾 | N:N |
| `PROTECTS_AGAINST` | Equipment(Protection) | Hazard | 灭火器 → 火灾 | N:N |
| `HAS_RISK` | Location | Hazard | A栋仓库 → 火灾风险 | 1:N |
| `EVACUATES_TO` | Location | AssemblyPoint | A栋 → 东门广场 | 1:N |
| `LEADS_TO` | Hazard | Hazard | 火灾 → 浓烟 | 1:N（连锁反应）|
| `RESPONDS_TO` | Person | Event | 消防队长 → 火情事件 | 1:N |
| `MANAGES` | Person | Location | 安全主管 → A栋 | 1:N |

### 3. 推理规则（Inference Rules）

本体论让我们能做以下推理：

```cypher
// 规则 1：传递推理
// 如果 Procedure MITIGATES Hazard，且 Hazard LEADS_TO Hazard2
// 则 Procedure 也间接缓解 Hazard2
MATCH (p:Procedure)-[:MITIGATES]->(h1:Hazard)-[:LEADS_TO]->(h2:Hazard)
RETURN p.name, h2.name

// 规则 2：约束校验
// 如果一个关系的主体/客体类型不匹配本体约束，标记为可疑
// 比如 MITIGATES 的主体不是 Procedure → 数据质量问题

// 规则 3：级联影响
// 某 Location 发生 Hazard，找出所有关联的 Procedure 和 Equipment
MATCH (loc:Location)-[:HAS_RISK]->(h:Hazard)
OPTIONAL MATCH (p:Procedure)-[:MITIGATES]->(h)
OPTIONAL MATCH (e:Equipment)-[:DETECTS|PROTECTS_AGAINST]->(h)
RETURN loc, h, collect(p), collect(e)
```

### 4. 为什么需要本体论？

三个原因：

1. **约束关系抽取**：LLM 抽取关系时，本体告诉它"MITIGATES 的主体必须是 Procedure"，大幅减少错误关系。没有本体约束，LLM 可能生成"灭火器 MITIGATES 火灾预案"这种荒谬关系。

2. **支持推理**：有了本体，系统能做传递推理。比如识别到"火灾"，通过 `LEADS_TO` 推导出"浓烟"，再通过 `DETECTS` 找到所有烟感器，这是单纯向量检索做不到的。

3. **数据质量校验**：本体定义了类型约束。入库时可以自动检测"这个关系的主体是 Location 但应该是 Procedure"，标记为可疑数据，而不是直接入库污染图谱。

### 5. 本体如何维护？

- 使用 Protégé（斯坦福开源本体编辑器）做初始建模
- 导出为 OWL/RDF 格式，作为管线的约束配置
- 新增实体类型时，先在本体层定义，再更新管线 Prompt
- 本体版本化管理，当前 v2.3，共迭代了 18 次

---

## Q8: NER 实体抽取具体怎么做的？模型选择和准确率如何保证？

**考察点**：候选人对 NLP 核心技术细节的掌握

**回答模板**：

> NER（Named Entity Recognition，命名实体识别）是从非结构化文本中自动识别并分类命名实体的技术。比如从"2024年3月A栋仓库发生火灾"中识别出：
> - `A栋仓库` → Location
> - `火灾` → Hazard
> - `2024年3月` → Event 时间属性

**我们的 NER 方案**：

### 方案对比

| 方案 | F1 Score | 速度 | 成本 | 长尾覆盖 |
|------|---------|------|------|---------|
| 规则/正则 | 0.45 | 极快 | 零 | 差 |
| BiLSTM-CRF | 0.72 | 快 | 低 | 中 |
| Spark NLP (预训练) | 0.78 | 快 | 低 | 中 |
| LLM Few-shot | 0.91 | 慢 | 高 | 好 |
| **混合方案 (我们的)** | **0.91** | **中** | **中** | **好** |

### 混合方案架构

```
文本 Chunk
    │
    ▼
┌──────────────────┐
│ Spark NLP (本地)  │  粗提取，F1 0.78
│ 10 种实体类型     │  速度快，零 API 成本
└────┬──────────┬──┘
     │          │
     │ 高置信度  │ 低置信度
     │ (>0.85)  │ (0.6-0.85)
     ▼          ▼
   直接入库    LLM 校正
              Few-shot Prompt
              10 个示例
              └→ 校正后实体
```

### LLM Few-shot Prompt 设计

```
你是一个 EHS（环境健康安全）领域的命名实体识别专家。

请从以下文本中识别所有实体，并按 10 种类型分类：
Hazard(危险源), Equipment(设备), Location(位置), Person(人员角色),
Procedure(预案/规程), Chemical(化学品), RiskLevel(风险等级),
AssemblyPoint(集合点), Regulation(法规标准), Event(事故事件)

示例 1:
文本: "B栋3楼化学品仓库发生乙醇泄漏，安全主管张三立即启动应急预案"
输出: [
  {"entity": "B栋3楼化学品仓库", "type": "Location"},
  {"entity": "乙醇", "type": "Chemical"},
  {"entity": "泄漏", "type": "Hazard"},
  {"entity": "安全主管", "type": "Person"},
  {"entity": "张三", "type": "Person"},
  {"entity": "应急预案", "type": "Procedure"}
]

请识别以下文本:
{chunk_text}

输出格式: JSON 数组
```

### 准确率保证

1. **置信度分级**：
   - > 0.85：自动入库
   - 0.70 - 0.85：人工抽检（每天约 200 条）
   - < 0.70：丢弃

2. **领域微调**：
   - 用标注数据对 BERT 做轻量微调（QLoRA），1000 条标注样本
   - 微调后 Spark NLP 的 F1 从 0.78 提升到 0.83

3. **持续学习**：
   - 人工校正结果回写训练集
   - 每月重新微调一次模型
   - 模型版本追踪（MLflow）

---

## Q9: 非结构化文档如何通过分布式管线构建图谱？大规模场景下如何加速？

**考察点**：候选人是否处理过大规模数据，是否了解分布式计算

**回答模板**：

> 2 万文档如果单机串行处理，按每文档 30 秒算，需要 167 小时。我们引入 **Ray 分布式框架**，把处理时间压缩到 18 小时。

### Ray 分布式管线架构

```python
import ray
from ray.data import Dataset

# 1. 初始化 Ray 集群
ray.init(address="auto", namespace="ehs-pipeline")

# 2. 加载文档为 Ray Dataset
documents = ray.data.read_paths(
    "s3://ehs-docs/**/*.pdf",
    parallelism=200  # 200 个并行分片
)

# 3. 管线：解析 → NER → 关系抽取 → 实体对齐 → 写入
parsed = documents.map(parse_document, num_gpus=0)
chunks = parsed.flat_map(split_chunks, num_gpus=0)
entities = chunks.map(extract_entities, num_gpus=0.25)  # LLM 需要 GPU
relations = entities.map(extract_relations, num_gpus=0.5)
resolved = relations.map_batch(resolve_entities)  # 批量对齐

# 4. 写入 Neo4j
resolved.write_neo4j(
    uri="bolt://neo4j:7687",
    batch_size=500,
    max_retries=3
)
```

### Ray 的优势

| 对比维度 | Celery/Airflow | Ray |
|---------|---------------|-----|
| 任务编排 | 需要 DAG 定义 | 原生 map/flat_map |
| 数据传递 | 需要 Redis/RabbitMQ | 共享内存/对象存储 |
| GPU 调度 | 不支持细粒度 | 支持 GPU 分数分配 |
| 容错 | 需要手动配置 | 自动重试 + checkpoint |
| 扩展性 | 需要额外 worker | 自动弹性伸缩 |

### 关键优化

1. **GPU 分数分配**：
   - NER 用 0.25 GPU（LLM 推理不需要整卡）
   - 关系抽取用 0.5 GPU（更复杂的 Prompt 需要更多显存）
   - 一台 A100 可以并发跑 4 个 NER 任务

2. **Checkpoint**：
   - 每个阶段完成后持久化中间结果
   - 管线中断后从最近 checkpoint 恢复，不用从头开始

3. **批次写入**：
   - Neo4j 写入是瓶颈，每批 500 条
   - 使用 `UNWIND` + `MERGE` 批量语句，比单条写入快 10 倍

---

## Q10: 向量入库流程是怎样的？和图谱构建如何同步？

**考察点**：向量检索与知识图谱的协同机制

**回答模板**：

> 向量入库和图谱构建是**并行但独立**的两条管线，在同一个文档处理流程中同时产出。

### 向量入库管线

```
文档 Chunk (512 tokens)
    │
    ▼
┌───────────────────────┐
│ BGE-large-zh-v1.5     │  Embedding 模型
│ 输入: 中文文本         │  输出: 1024 维向量
│ 批量: 256 chunks/batch │  速度: ~50 chunks/s (单卡 A100)
└───────────┬───────────┘
            ▼
┌───────────────────────┐
│ Milvus 写入            │
│ Collection: ehs_docs   │
│ Index: HNSW            │
│ Metric: IP (内积)      │
│ 批量: 1000 vectors/batch│
└───────────────────────┘
```

### 同步机制

```python
def process_document(doc_path: str):
    """处理单个文档，同时产出图谱实体和向量"""
    # 1. 解析和分块
    chunks = parse_and_split(doc_path)

    # 2a. NER → 关系抽取 → Neo4j 写入（异步）
    entities_task = extract_and_write_entities.delay(chunks)

    # 2b. Embedding → Milvus 写入（异步）
    vectors_task = embed_and_write_milvus.delay(chunks)

    # 3. 等待两个任务完成
    entities_result = entities_task.get(timeout=300)
    vectors_result = vectors_task.get(timeout=300)

    return {
        "doc": doc_path,
        "entities": entities_result["count"],
        "vectors": vectors_result["count"],
        "status": "completed"
    }
```

### 向量与图谱的关联

- 每个 Chunk 在 Milvus 中有向量，在 Neo4j 中有对应的 `Chunk` 节点
- 通过 `document_id` 和 `chunk_index` 关联
- 检索时可以做到"先向量召回候选 chunk，再从 chunk 节点出发在图谱中找关联实体"

---

## Q11: 你们的 GraphRAG 检索架构中，多模态输入如何驱动三路检索？

**考察点**：候选人对多模态 GraphRAG 的深度理解（结合当前项目实际实现）

**回答模板**：

> 这是我们项目的核心创新点。不是简单把图像描述拼到用户 query 后面，而是让多模态上下文中提取的结构化信息**分别驱动每一路检索**。

### 架构流程

```
用户输入: 图像 + 文本 query
    │
    ▼
┌─────────────────────────┐
│ 多模态处理器              │
│ ImageCaptioner /         │
│ VideoCaptioner           │
│ → MultimodalContext:    │
│   objects, actions,      │
│   hazards, summary       │
└────────┬────────────────┘
         │
         ▼
┌─────────────────────────┐
│ MultimodalEnhancer       │
│ 结构化化为检索参数:        │
│ - neo4j_hazards_zh       │  中文 hazard 列表
│ - es_hazard_terms_zh     │  中文 hazard 加权词
│ - es_object_terms_zh     │  中文 object 关键词
│ - milvus_enhanced_query  │  增强语义查询
│ - hazard_boost,          │  加权系数
│   object_boost           │
└────┬────┬────┬──────────┘
     │    │    │
     ▼    ▼    ▼
  Neo4j  ES  Milvus
  图谱    BM25  向量
  遍历    加权  语义召回
     │    │    │
     ▼    ▼    ▼
┌─────────────────────────┐
│ RRF 融合 + 多模态加权     │
│ Neo4j 结果 × 1.2 boost   │
│ (图谱关联置信度更高)       │
└────────┬────────────────┘
         ▼
┌─────────────────────────┐
│ BGE Reranker 重排序      │
│ Top50 → Top10           │
└─────────────────────────┘
```

### 关键设计决策

1. **语言对齐**：VLM 输出英文（"fire", "smoke"），但中文文档系统需要中文。我们在 MultimodalEnhancer 中维护了英中映射表，确保 hazard/object/action 都被翻译为中文后再送入检索管线。

2. **Neo4j 图谱驱动**：用检测到的中文 hazard 直接驱动 `search_hazards` 方法，执行 Cypher 查询遍历图谱，找到关联的设备、预案、疏散路线等。这是纯文本 query 做不到的——用户没问"火灾"，但图像识别到了"火灾"，系统自动补全了关联信息。

3. **ES BM25 加权**：用 hazard 和 object 关键词构建 bool should 查询，hazard 关键词 boost 2.0，object 关键词 boost 1.5，确保高相关术语的文档排在前面。

4. **RRF 融合时的多模态加权**：Neo4j 来源的文档在 RRF 融合时获得 1.2x 加权，因为图谱关联代表的是确定的业务关系，比单纯的文本/语义匹配更可信。

---

## Q12: 生产级 GraphRAG 的容错和降级策略是怎样的？

**考察点**：候选人是否考虑过生产环境的可靠性

**回答模板**：

> 我们的三路检索有一个核心设计原则：**任何一路故障都不影响整体服务**。

### 容错策略

```python
# 每路检索独立超时，异常不影响其他路
async def _safe_retrieve(retriever, timeout=15.0) -> List[Document]:
    try:
        return await asyncio.wait_for(
            retriever.search(query, top_k),
            timeout=timeout
        )
    except asyncio.TimeoutError:
        logger.warning(f"{retriever.__class__.__name__} timeout")
        return []
    except Exception as e:
        logger.error(f"{retriever.__class__.__name__} failed: {e}")
        return []

# 三路并行，故障路返回空列表
es, milvus, neo4j = await asyncio.gather(
    _safe_retrieve(es_retriever),
    _safe_retrieve(milvus_retriever),
    _safe_retrieve(neo4j_retriever),
)
```

### 降级路径

| 故障场景 | 降级策略 | 影响 |
|---------|---------|------|
| ES 超时 | 仅用 Milvus + Neo4j | 关键词匹配缺失，语义和图谱仍可用 |
| Milvus 超时 | 仅用 ES + Neo4j | 语义召回缺失，BM25 和图谱仍可用 |
| Neo4j 超时 | 仅用 ES + Milvus | 图谱推理缺失，退化为普通 RAG |
| 两路超时 | 仅用正常的一路 | 精度下降，但仍有召回 |
| 三路全超时 | 返回空结果 + 告警 | 触发 P1 告警，人工介入 |
| Reranker 超时 | 使用 RRF 原始排序 | 排序精度下降 ~5%，但结果可用 |

### 监控指标

- 每路检索的 P50/P95/P99 延迟
- 每路检索的贡献率（返回结果占总结果的比例）
- RRF 融合后的分数分布
- 降级触发频率（超过 5%/天触发告警）

---

*（第二部分完，后续 Q&A 见第三部分）*

  4. 怎么手动触发 manual job + 为什么是手动的                                                                                                   
                                                                                                                                                
  怎么触发                                                                                                                                      
                                                                                             
  在 GitLab Web UI 中：                                                                                                                         
  1. 打开 http://localhost:8090/root/ehs-interview/-/pipelines                                                                                  
  2. 点击 Pipeline #6                                                                                                                           
  3. 看到每个 manual job 旁边有个 播放按钮 (▶)，点击即触发                                                                                      
                                                                                                        
  或通过 API：                                                                                                                                  
  # 触发 train:qlora                                                                         
  curl -X POST --header "PRIVATE-TOKEN: <你的token>" \                                                                                          
    "http://localhost:8090/api/v4/projects/1/jobs/<job_id>/play"                                                                                
                                                                                                                                                
  为什么设计成手动                                                                                                                              
                                                                                             
  ┌────────────────┬─────────────────────────────────────────────────────────────────┬──────────────────────────────────────────────────────┐   
  │      Job       │                            手动原因                             │                     生产中怎么做                     │   
  ├────────────────┼─────────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤   
  │ deploy:helm-up │ 部署到 K8s 是高风险操作。不能每次代码 push                      │ 生产环境通常设置为：main 分支 push → 自动部署到      │   
  │ date           │ 就自动部署，需要人确认后再发布                                  │ staging，从 staging 到 production → 手动审批（GitLab │   
  │                │                                                                 │  的 environment + approval 机制）                    │   
  ├────────────────┼─────────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤   
  │                │ ML 训练耗资源（时间+GPU+电费），且训练需要人工选择：用哪个模型  │ 生产环境：通常由事件触发（如：新数据到达、模型性能下 │   
  │ train:qlora    │ 、什么超参、哪个数据集                                          │ 降告警），或用 cron schedule 定时触发（GitLab CI     │   
  │                │                                                                 │ 支持 schedule），或用 webhook 从外部系统触发         │   
  ├────────────────┼─────────────────────────────────────────────────────────────────┼──────────────────────────────────────────────────────┤   
  │                │ 依赖训练完成，且模型注册后可能自动部署，需要人工确认训练指标合  │ 生产环境：通常与 train job 链式自动执行（needs:      │
  │ register:model │ 格才注册                                                        │ ["train:qlora"]），但增加质量门禁（如：loss <        │   
  │                │                                                                 │ 阈值、accuracy > 阈值才自动注册，否则通知人工审批）  │   
  └────────────────┴─────────────────────────────────────────────────────────────────┴──────────────────────────────────────────────────────┘
                                                                                                                                                
  生产级 CI/CD 典型配置                                                                                                                         
                                                
  # 自动触发（push 到 main 即执行）                                                                                                             
  test:java, test:python      → always                                                       
  security scans              → always                                                                                                          
  build images                → always            
                                                                                                                                                
  # 条件触发                                                                                 
  deploy:staging              → auto on main branch (deploy to staging)                                                                         
  deploy:production           → manual (需要人工审批)
                                                                                                                                                
  # 定时/事件触发                                                                                                                               
  train:qlora                 → schedule: "0 2 * * 1" (每周一凌晨2点)                                                                           
                               → OR webhook trigger (新数据推送时)                                                                              
  eval:ragas                  → schedule: "0 6 * * *" (每天早上6点)                                                                             
                                                                                                                                                
  总结：manual 不是偷懒，是安全边界。生产中会把高频低风险的操作自动化（测试、构建、staging 部署），把低频高风险的操作保留人工审批（production
  部署、模型发布）。                                                                                                                            
                      

# EHS 缺失功能实施计划: vLLM + QLoRA + Prompt 版本管理 + 多模态

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 补充 EHS 项目三个缺失功能 + 多模态集成，使简历技术覆盖率达 95%+

**Tech Stack:** vLLM (PageAttention), QLoRA (4-bit + LoRA), Karpathy AutoResearch 思想, 多模态 GraphRAG

---

## Task 1: vLLM 客户端模块

**Description:** 创建 vLLM 高性能推理客户端，替代现有 OpenAI SDK 直连方式，支持 PageAttention 推理优化。

**Files to create:**
- `python/ai_service/clients/vllm_client.py` — vLLM 客户端 (Config + client class)
- `python/ai_service/clients/__init__.py` — clients 包初始化

**Design:**
- 遵循现有 config.py 的 `@dataclass` + `__post_init__` 模式创建 VLLMConfig
- VLLMClient 类封装 vLLM OpenAI 兼容 API 调用
- 支持异步调用 (asyncio)，与现有 retriever 模式一致
- 支持流式输出 (streaming)
- 集成 Prometheus 指标 (ai_llm_calls_total, ai_llm_tokens_total)
- server.py lifespan 中初始化

**Environment variables:**
- `VLLM_BASE_URL` — vLLM server URL (default: `http://localhost:8001/v1`)
- `VLLM_MODEL` — model name (default: `Qwen/Qwen2.5-7B-Instruct`)
- `VLLM_API_KEY` — API key (default: `empty`)
- `VLLM_MAX_TOKENS` — max generation tokens (default: `2048`)
- `VLLM_TEMPERATURE` — temperature (default: `0.7`)

---

## Task 2: QLoRA 微调脚本

**Description:** 创建 QLoRA 4-bit 量化 + LoRA 微调脚本，支持 EHS 安全领域知识注入，使用 MLflowTracker 进行实验追踪。

**Files to create:**
- `python/scripts/qlora_finetune.py` — QLoRA 训练主脚本

**Design:**
- 使用 bitsandbytes 4-bit NF4 量化加载基座模型
- LoRA 配置: rank=16, alpha=32, dropout=0.05, target_modules=["q_proj", "v_proj", "k_proj", "o_proj"]
- 训练数据: EHS 场景数据生成器 (复用 utils/scenario_generator.py 的数据结构)
- 使用 MLflowTracker (ai_service/evals/mlflow_tracker.py) 记录实验指标
- 支持 resume from checkpoint
- 输出 LoRA adapter 权重到指定目录
- 依赖: transformers, peft, bitsandbytes, trl, accelerate, mlflow

---

## Task 3: Prompt 版本管理 + AutoResearch 自主优化

**Description:** 实现 Prompt 版本管理系统，集成 Karpathy AutoResearch 核心思想 (autonomous experiment loop: modify → verify → keep/discard → repeat)，与 QLoRA 微调结合。

**Files to create:**
- `python/ai_service/prompts/__init__.py` — prompts 包
- `python/ai_service/prompts/config.py` — PromptConfig + PromptRegistry
- `python/ai_service/prompts/registry.py` — Prompt 注册表 (版本管理、语义版本号)
- `python/ai_service/prompts/optimizer.py` — AutoResearch 自主优化循环
- `python/ai_service/prompts/templates/` — YAML 模板目录
  - `risk_perception_v1.0.0.yaml`
  - `plan_retrieval_v1.0.0.yaml`
  - `path_planning_v1.0.0.yaml`
  - `resource_dispatch_v1.0.0.yaml`

**Design:**

### Prompt 版本管理
- 语义版本号: `v{major}.{minor}.{patch}` (如 `v1.0.0`, `v1.1.0`)
- YAML 模板存储: id, name, version, content, metadata, quality_score
- PromptRegistry: register, get_version, list_versions, get_active_version, set_active
- 每个 agent 对应一个 prompt 模板文件

### AutoResearch 自主优化循环
核心思想来自 Karpathy AutoResearch:
1. **Generate**: 修改 prompt 模板 (LLM 辅助修改或手动变异)
2. **Verify**: 在验证集上运行评估 (使用 AgentEvaluator 计算质量分数)
3. **Keep/Discard**: 质量分数 > 阈值 → 保留新版本; 否则丢弃
4. **Repeat**: 继续迭代直到收敛或达到最大轮次

```python
class AutoResearchOptimizer:
    """Autonomous prompt optimization loop inspired by Karpathy AutoResearch."""
    
    async def run_experiment(self, prompt_id: str, max_rounds: int = 20):
        for round in range(max_rounds):
            # 1. Generate: mutate prompt
            new_prompt = self.mutate(prompt_registry.get(prompt_id))
            # 2. Verify: evaluate quality
            score = await self.evaluate(new_prompt)
            # 3. Keep/Discard: threshold gate
            if score > current_best_score:
                prompt_registry.register(new_prompt, score=score)
                current_best_score = score
            # 4. Repeat
```

### 与 QLoRA 结合
- AutoResearch 优化后的 prompt 作为 QLoRA 微调的 instruction 模板
- 微调后的模型再用 AutoResearch 验证 prompt 效果
- 形成闭环: prompt 优化 → 模型微调 → 评估 → 反馈

---

## Task 4: 多模态 GraphRAG 增强

**Description:** 为 GraphRAG 推理输入添加多模态数据处理能力，从图像/视频中提取结构化描述，作为额外上下文注入 RAG 检索。

**Files to create:**
- `python/ai_service/multimodal/__init__.py`
- `python/ai_service/multimodal/processor.py` — 多模态数据处理器
- `python/ai_service/multimodal/image_captioner.py` — 图像描述提取
- `python/ai_service/multimodal/video_captioner.py` — 视频关键帧提取 + 描述

**Design:**
- 图像: 使用 VLM (Vision-Language Model) API 提取场景描述 (火灾、烟雾、人员位置等)
- 视频: 关键帧提取 (每 N 秒一帧) + 逐帧描述 → 时间线摘要
- 输出格式: `MultimodalContext` (结构化 JSON: objects, actions, hazards, timestamp)
- 注入点: GraphRAG 检索前，将 multimodal context 拼接到 query 中作为增强
- 复用现有 retriever 模式，多模态数据作为额外 context documents

**Integration with GraphRAG:**
```
Query → [Multimodal Processor] → enriched_query_with_context
enriched_query → [ES + Milvus + Neo4j] → RRF Fusion → BGE Rerank → Results
```

---

## Task 5: PARTIAL 覆盖项详细说明文档

**Description:** 为代码覆盖分析中识别的 PARTIAL 覆盖项编写详细说明文档。

**Files to create:**
- `docs/plans/coverage-gap-analysis.md`

**Content:** 分析以下 PARTIAL 项:
1. Istio Service Mesh — 未实际部署，只有配置文件
2. Ragas 评估 — 框架存在但未在 CI 中自动运行
3. AgentEvaluator — 基础实现缺少完整验证集
4. MLflow 实验追踪 — 集成但未在生产流程中使用

每项说明: 当前状态、缺失部分、面试回答话术、补充优先级

---

## 执行顺序

1. Task 1: vLLM 客户端 (2-3 小时)
2. Task 2: QLoRA 微调脚本 (3-4 小时)
3. Task 3: Prompt 版本管理 + AutoResearch (4-5 小时)
4. Task 4: 多模态 GraphRAG (3-4 小时)
5. Task 5: 覆盖分析文档 (1 小时)

每个 Task 使用 subagent-driven-development 模式，子代理内部采用 TDD 循环。

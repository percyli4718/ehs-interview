# 面试深文：AI 项目的 CI/CD 与质量保障体系

> 目标读者：不了解 AI 项目如何做 CI/CD 的面试官
> 面试场景：被问到"你们的模型怎么保证质量？"、"CI/CD 怎么做的？"

---

## 一、AI 项目 CI/CD 和传统项目的区别？

传统项目 CI/CD：
```
代码提交 → 单元测试 → 集成测试 → 构建镜像 → 部署
```

AI 项目 CI/CD（多了质量评估环节）：
```
代码提交 → 单元测试 → RAG 质量评估(Ragas) → Agent 行为评估 → 构建镜像 → 部署
```

**核心区别**：AI 项目不仅要看代码能不能跑，还要看模型输出质量够不够好。这就是为什么我们需要 Ragas 和 AgentEvaluator。

---

## 二、整体 CI/CD 架构

```
开发者 push 代码到 GitHub
        │
        ▼
┌───────────────────────────────────┐
│        GitHub Actions CI          │
│                                   │
│  job 1: test（单元测试）            │
│    → pytest python/               │
│    → 139 tests, all pass          │
│                                   │
│  job 2: ragas-eval（RAG 质量评估）  │
│    → 用标准问题集测试 RAG 输出       │
│    → faithfulness ≥ 0.7 才通过      │
│                                   │
│  job 3: agent-eval（Agent 评估）    │
│    → 用标注场景测试 Agent 决策       │
│    → 整体评分 ≥ 0.7 才通过          │
│                                   │
│  job 4: build（构建 + 推送镜像）     │
│    → docker build + docker push    │
└───────────────────────────────────┘
        │
        ▼ （全部通过后）
┌───────────────────────────────────┐
│        部署到 K8s 集群              │
└───────────────────────────────────┘
```

---

## 三、Ragas 评估 — 评估 RAG 输出质量

### 3.1 什么是 Ragas？

Ragas 是一个开源的 RAG 评估框架，它回答一个核心问题：**"我的 RAG 系统回答得好不好？"**

它从 3 个维度评估：

| 维度 | 评估什么 | 举例 |
|------|---------|------|
| **Faithfulness（忠实度）** | 回答是否基于检索到的上下文？ | 检索到"火灾应疏散"，回答却说"火灾应灭火" → 低分 |
| **Answer Relevance（相关性）** | 回答是否切题？ | 问"怎么疏散"，回答"怎么防火" → 低分 |
| **Context Precision（上下文精度）** | 检索到的上下文是否相关？ | 检索到一堆无关文档 → 低分 |

### 3.2 我们在项目中的实现

**文件**：`python/ai_service/evals/ragas_evaluator.py`（578 行）

```python
class RagasEvaluator:
    """RAG 质量评估器"""

    async def evaluate_faithfulness(self, question, answer, contexts):
        """回答是否忠实于检索到的上下文"""
        # 优先用 Ragas 库评估，没有安装则用启发式评分
        if RAGAS_AVAILABLE:
            return await ragas.evaluate(
                Faithfulness(),
                question=question, answer=answer, contexts=contexts
            )
        return self._heuristic_faithfulness(question, answer, contexts)
```

**评估脚本**：`scripts/run_ragas_eval.py`

```python
# 原理：
# 1. 从 validation_questions.json 加载标准问题集
# 2. 对每个问题调用 GraphRAG retrieve() 获取回答
# 3. RagasEvaluator 打分
# 4. 输出评估报告
# 5. 如果平均分 < 0.7，CI 失败
```

### 3.3 标准问题集（validation dataset）

```json
[
  {
    "question": "仓库发生火灾时应该如何疏散人员？",
    "expected_keywords": ["疏散路线", "集合点", "清点人数"],
    "context_sources": ["fire_evacuation_plan", "emergency_contacts"]
  }
]
```

### 3.4 CI 中的 Ragas Job

```yaml
ragas-eval:
  runs-on: ubuntu-latest
  steps:
    - run: pytest python/ai_service/evals/tests/ -v
    - run: python scripts/run_ragas_eval.py
      # 输出:
      # Faithfulness: 0.82 ✓ (≥ 0.7)
      # Answer Relevance: 0.78 ✓ (≥ 0.7)
      # Context Precision: 0.75 ✓ (≥ 0.7)
      # Overall: 0.78 ✓ PASS
```

---

## 四、AgentEvaluator — 评估 Agent 决策质量

### 4.1 什么是 Agent 评估？

EHS 系统有一个四级 Agent 工作流：

```
风险感知 → 预案检索 → 路径规划 → 资源调度
```

我们需要评估：**Agent 的决策对不对？**

### 4.2 评估维度

`python/ai_service/evals/agent_evaluator.py`（380 行）定义了三个维度：

| 维度 | 评估什么 | 方法 |
|------|---------|------|
| **工具调用正确性** | Agent 是否调用了正确的工具？ | 对比预期工具列表与实际调用记录 |
| **工作流完整性** | Agent 是否走完所有步骤？ | 对比预期工作流步骤与实际执行步骤 |
| **响应相关性** | Agent 的输出是否切题？ | Jaccard 相似度 + 包含率 |

### 4.3 标注数据集

**文件**：`python/ai_service/evals/validation_dataset.json`

每个标注场景包含：

```json
{
  "scenario_id": "fire-level-1",
  "description": "一级火灾报警，仓库 A 区",
  "incident_type": "fire",
  "incident_level": "I",
  "sensor_data": { "temperature": 85, "smoke": 90, "gas": 10 },
  "expected_workflow": ["detect", "analyze", "decide", "dispatch", "report"],
  "expected_tools": [
    { "tool_name": "notify_fire_dept", "expected_params": {} },
    { "tool_name": "activate_alarm", "expected_params": {} }
  ],
  "expected_keywords": ["evacuation", "fire department", "alarm", "muster point"],
  "severity": "critical"
}
```

### 4.4 评估脚本：`scripts/run_agent_eval.py`

```python
# 原理：
# 1. 加载 validation_dataset.json 所有标注场景
# 2. 对每个场景，构建 AgentState 并 invoke 工作流
# 3. AgentEvaluator.evaluate(scenario_id, expected, actual_trace)
# 4. 汇总所有场景的分数
# 5. 输出评估报告，低于阈值则 CI 失败

# 输出示例：
# Scenario: fire-level-1
#   Tool Calls:    0.92 ✓
#   Workflow:      1.00 ✓
#   Relevance:     0.85 ✓
#   Overall:       0.92 ✓ PASS
#
# Scenario: chemical-spill-level-2
#   Tool Calls:    0.78 ✓
#   Workflow:      0.80 ✓
#   Relevance:     0.70 ✗ (below 0.7 threshold)
#   Overall:       0.76 ✗ FAIL
```

---

## 五、MLflow — 实验追踪与模型注册

### 5.1 为什么需要 MLflow？

做模型微调（QLoRA）时，你会跑很多次实验：

| 实验 | 学习率 | Batch Size | Epochs | Loss | 效果 |
|------|--------|-----------|--------|------|------|
| exp-1 | 2e-4 | 4 | 3 | 0.45 | 一般 |
| exp-2 | 1e-4 | 8 | 5 | 0.32 | 好 |
| exp-3 | 5e-5 | 16 | 3 | 0.51 | 差 |

没有 MLflow：靠脑子记，或者 Excel 表格手动记。
有了 MLflow：自动记录每次实验的参数、指标、模型权重，Web UI 可视化对比。

### 5.2 我们项目中的部署

**架构**：
```
QLoRA 训练脚本 → MLflowTracker → MLflow Server (port 5000)
                                      │
                              ┌───────┼───────┐
                              │       │       │
                         PostgreSQL  本地存储  Web UI
                         (参数存储)  (模型权重)  (可视化)
```

**docker-compose 配置**：
```yaml
mlflow:
  image: ghcr.io/mlflow/mlflow:v2.17.0
  command: mlflow server --host 0.0.0.0 --port 5000
           --backend-store-uri postgresql://mlflow:mlflow123@postgres/mlflow
           --default-artifact-root /mlruns
  ports: ["5000:5000"]
  volumes: ["mlflow_data:/mlruns"]
```

**代码集成**（QLoRA 脚本中）：
```python
from ai_service.evals.mlflow_tracker import MLflowTracker

tracker = MLflowTracker()
tracker.start_experiment("qlora-ehs-finetune", tags={"domain": "ehs"})
tracker.log_params({"learning_rate": 2e-4, "batch_size": 4})
tracker.log_metric("train_loss", 0.32)
tracker.log_artifact("./output/qlora-ehs/adapter_config.json")
tracker.end_experiment()
```

### 5.3 MLflow UI

访问 `http://localhost:5000` 可以看到：
- 所有实验列表，按时间排序
- 每次实验的参数对比（学习率、batch size 等）
- Loss 曲线对比
- 模型权重下载

---

## 六、GitHub Actions CI 配置文件

**文件**：`.github/workflows/ci.yml`

```yaml
name: EHS CI Pipeline
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.12' }
      - run: pip install -r python/requirements.txt
      - run: pytest python/ -v --tb=short

  ragas-eval:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: pip install -r python/requirements.txt
      - run: python scripts/run_ragas_eval.py
        env:
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}

  agent-eval:
    runs-on: ubuntu-latest
    needs: test
    steps:
      - uses: actions/checkout@v4
      - run: pip install -r python/requirements.txt
      - run: python scripts/run_agent_eval.py
```

---

## 七、面试高频追问

### Q: 为什么不自己写评估指标，非要用 Ragas？

**A**: Ragas 是 RAG 评估的行业标准，已经被 HuggingFace 官方推荐。它的 Faithfulness、Context Precision 等指标经过大量验证，比我们自己写的启发式规则更可靠。我们的代码中也做了 fallback：Ragas 不可用时用启发式评分作为降级方案。

### Q: Agent 评估的标注数据集怎么来的？

**A**: 由 EHS 业务专家（顾问组 4 人）提供典型场景的正例和反例，覆盖火灾、化学品泄漏、区域入侵等核心用例。每个场景标注预期工作流步骤、预期工具调用、预期响应关键词。这是一个持续积累的过程，新场景发现后就补充到数据集中。

### Q: MLflow 和 LangFuse 有什么区别？

**A**: MLflow 管模型实验（训练参数、Loss 曲线、模型权重），LangFuse 管 LLM 运行时追踪（每次 prompt 的输入输出、token 用量、延迟）。两者互补：MLflow 管训练时，LangFuse 管推理时。

---

## 八、关键文件索引

| 文件 | 作用 |
|------|------|
| `.github/workflows/ci.yml` | CI 流水线配置 |
| `scripts/run_ragas_eval.py` | Ragas 自动化评估 |
| `scripts/run_agent_eval.py` | Agent 自动化评估 |
| `python/ai_service/evals/ragas_evaluator.py` | Ragas 评估器 |
| `python/ai_service/evals/agent_evaluator.py` | Agent 评估器 |
| `python/ai_service/evals/validation_dataset.json` | 标注数据集 |
| `python/ai_service/evals/mlflow_tracker.py` | MLflow 追踪器 |
| `docker-compose.yml` | MLflow Server 部署 |

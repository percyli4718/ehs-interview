# Harness Engineering 入门（一）：从 Prompt 工程到驾驭工程的范式跃迁

> **系列导言**：这是"Harness Engineering：从小白到专家"系列的第一篇。本系列共 4 篇，带你从零基础理解 Harness Engineering 的核心理念，掌握 Multi-Agent 架构设计，最终具备生产级 AI 系统构建能力。所有代码示例均可在 GitHub 开源项目中找到对应实现。

**本系列路线**：
- 第一篇（本文）：为什么需要 Harness Engineering？核心理念是什么？
- 第二篇：Multi-Agent 架构设计与主流框架选型
- 第三篇：生产级部署与安全治理
- 第四篇：从零到一构建一个完整的 GraphRAG + Multi-Agent 系统

---

## 引言：一个让你困惑的现象

你可能遇到过这样的场景：

用 ChatGPT 写了一段代码，运行良好。换了个时间再问同样的问题，输出完全不一样。

给 Claude 写了一个完美的 Prompt，效果很好。换了个稍微不同的问法，效果天差地别。

让 AI 生成一份报告，格式正确、内容丰富，但里面有两处事实是编造的。

**这些不是你的问题。这是 LLM 的本质特征：非确定性（Nondeterministic）。**

同样的输入，不同的输出。这不是 Bug，而是 LLM 的设计如此。

那怎么让一个非确定性的东西，在生产环境中稳定可靠地工作？

答案不是"更好的 Prompt"。答案是 **Harness Engineering（驾驭工程）**。

---

## 一、什么是 Harness Engineering？

### 1.1 一个比喻

想象你有一匹千里马（这就是 LLM）。

- **Prompt Engineering** 是学会用不同的语气对马说话："快跑"、"请跑快点"、"你跑起来真帅"
- **Context Engineering** 是给马戴上眼罩，让它只看到跑道，不看到路边的草地
- **Harness Engineering** 是设计马鞍、缰绳、赛道、障碍物、计时器、兽医检查站、饲料配给 —— 让马能自主完成比赛

**千里马再好，没有马鞍，你也骑不稳。**

2026 年 4 月，ThoughtWorks 的 Birgitta Böckeler 在 Martin Fowler 网站发表了一篇文章，提出了一个公式：

> **Agent = Model + Harness**

模型只是引擎，Harness 才是让引擎真正工作的系统。

### 1.2 官方定义

2026 年 2 月，OpenAI 在《[Harness Engineering: Leveraging Codex in an Agent-First World](https://openai.com/index/harness-engineering/)》中给出了最权威的定义：

> **Harness Engineering 是设计、构建和维护 AI Agent 运行环境的工程学科。它包括上下文交付、工具接口、规划产物、权限控制、记忆管理、验证沙箱和 Agent 循环结构。**

OpenAI 做了一个实验：用 Codex Agent 在 5 个月内构建了一个 **百万行代码的生产系统**，零人工手写代码。连指导 Agent 如何工作的 `AGENTS.md` 文件都是 Codex 自己写的。

这说明什么？**当 Harness 设计得好，Agent 可以自主完成整个软件工程生命周期。**

### 1.3 三个阶段对比

| 阶段 | 核心问题 | 工具 | 产出 | 局限性 |
|------|---------|------|------|--------|
| **Prompt Engineering** | "怎么说 LLM 才懂？" | 提示词模板 | 单次对话响应 | 只管输入，不管输出和环境 |
| **Context Engineering** | "LLM 需要知道什么？" | RAG、文档索引、代码库检索 | 增强后的上下文 | 只管"输入质量"，不管"执行环境" |
| **Harness Engineering** | "如何设计环境让 Agent 自主可靠工作？" | 约束系统、工具链、验证循环、反馈回路 | 完整的自主工作流 | 需要系统性思维和工程能力 |

**关键洞察**：这三个阶段不是替代关系，而是包含关系。Harness Engineering 包含了 Context Engineering 和 Prompt Engineering，但增加了它们没有的东西：**执行环境、验证机制、反馈回路、权限控制。**

---

## 二、Harness Engineering 的七大组件

根据 [ai-boost/awesome-harness-engineering](https://github.com/ai-boost/awesome-harness-engineering) 的策展，Harness Engineering 包含七个核心组件。我们一个一个来拆解。

### 2.1 上下文交付（Context Delivery）

**问题**：Agent 不知道你项目的隐性知识。

**解决方案**：分层交付上下文。

Martin Fowler 的文章中将上下文分为三层：

```
L0: 项目全局上下文（每次都给）
    ├── 项目结构、技术栈、关键文件路径
    └── CLAUDE.md / AGENTS.md（编码规范）

L1: 模块上下文（按任务动态加载）
    ├── 相关模块的代码片段
    └── 相关的测试用例

L2: 完整代码上下文（深度任务需要时加载）
    ├── 完整的相关文件内容
    └── 历史设计决策文档
```

**实际例子**：

你在用 Claude Code 开发一个 Python 项目。`CLAUDE.md` 就是 L0 级别的上下文工程：

```markdown
# 项目：EHS 智能安保决策中台

## 技术栈
- 后端：FastAPI (Python)
- 检索：Elasticsearch + Milvus + Neo4j
- AI：vLLM + BGE 嵌入模型

## 编码规范
- 所有异步函数必须有超时处理
- 错误日志必须包含 traceback
- 不允许在循环中调用 LLM
```

这就是 Martin Fowler 说的 **"Encoding Team Standards"（编码团队标准）** 模式：把团队规范编码为可执行的文档，Agent 每次都会遵守。

### 2.2 工具接口（Tool Interfaces）

**问题**：Agent 需要与外部世界交互。

**解决方案**：定义清晰的工具接口。

工具接口设计的好坏，直接决定 Agent 的能力上限。

**差的工具设计**：
```python
# 给 Agent 一个万能函数，什么都干
def do_everything(action: str, params: dict):
    ...
```

**好的工具设计**：
```python
# 每个工具有明确的职责、输入、输出
@tool
def search_documents(query: str, top_k: int = 10) -> List[Document]:
    """检索相关文档"""
    ...

@tool
def generate_report(context: str, format: str = "markdown") -> str:
    """生成报告"""
    ...

@tool
def save_to_database(record: dict, table: str) -> bool:
    """保存记录到数据库"""
    ...
```

**设计原则**：
- 每个工具有单一职责
- 输入输出类型明确
- 有错误处理和超时机制
- 工具名和参数名让 LLM 能理解

### 2.3 规划产物（Planning Artifacts）

**问题**：Agent 做事没有计划，走一步看一步。

**解决方案**：要求 Agent 先输出计划，再执行。

Anthropic 在《[Harness Design for Long-Running Application Development](https://www.anthropic.com/engineering/harness-design-long-running-apps)》中提出的三 Agent 架构，核心就是 Planner 角色：

```
Planner 输出计划：
├── 任务列表（按优先级排序）
├── 每个任务的输入和预期输出
├── 任务之间的依赖关系
└── 验证每个任务完成的标准
```

**实际例子**：

不写计划：
> "帮我写一个用户管理系统"

写计划：
> "请先生成实施计划，包含：1) 需求分析 2) 数据库设计 3) API 设计 4) 实现步骤 5) 测试计划。等计划确认后再开始执行。"

这就是 Martin Fowler 的 **"Design-First Collaboration"（设计优先协作）** 模式：先有设计，再有代码。

### 2.4 权限控制（Permissions）

**问题**：Agent 可能会做出危险操作（删除文件、发送请求、修改数据库）。

**解决方案**：最小权限原则。

```yaml
# AGENTS.md 中的权限配置
permissions:
  read:   # 允许读取
    - src/**/*.py
    - tests/**/*.py
  write:  # 允许写入
    - src/**/*.py
    - tests/**/*.py
  execute: # 允许执行
    - pytest
    - mypy
  deny:   # 绝对禁止
    - rm -rf
    - git push --force
    - DROP TABLE
```

Claude Code 的默认策略就是 **只读**，需要用户批准才能写入和执行。

### 2.5 记忆管理（Memory）

**问题**：Agent 会"遗忘"之前的决策和上下文。

**解决方案**：持久化记忆系统。

```
短期记忆：当前对话上下文（会话内有效）
    ↓
中期记忆：任务计划、设计决策（跨任务有效）
    ↓
长期记忆：项目知识库、历史经验（跨会话有效）
```

DeerFlow 2.0 就实现了持久化记忆，Agent 跨会话保持记忆，重复任务表现越来越好。

**实际例子**：

```python
# 简单的记忆存储
memory = {
    "decisions": [
        {"timestamp": "2026-04-20", "decision": "使用 RRF 融合而不是简单加权", "reason": "RRF 对不同来源的分数标准化更好"},
        {"timestamp": "2026-04-21", "decision": "Neo4j 关系类型固定为 8 种", "reason": "当前业务场景只需要 8 种关系"}
    ],
    "learnings": [
        {"type": "operational", "insight": "BGE 模型首次加载需要 39 秒，需要预热"}
    ]
}
```

### 2.6 验证沙箱（Verification & Sandboxing）

**问题**：Agent 生成的代码可能有问题，不能直接上生产。

**解决方案**：在沙箱中验证后再发布。

OpenAI 的做法：
> Codex 在完全隔离的环境中工作 —— 独立的容器、独立的数据库、独立的日志。任务完成后，环境被销毁。只有通过了所有测试的代码才能合并到主分支。

**验证层次**：

```
第一层：语法检查（Lint）
    ↓
第二层：类型检查（Type Check）
    ↓
第三层：单元测试（Unit Test）
    ↓
第四层：集成测试（Integration Test）
    ↓
第五层：端到端测试（E2E Test）
    ↓
第六层：LLM 评估（LLM-as-Judge）
```

### 2.7 Agent 循环结构（Agent Loop）

**问题**：Agent 如何自主决定下一步做什么？

**解决方案**：设计 Agent 的循环逻辑。

最简单的 Agent 循环：

```python
while not task_complete:
    observation = observe(environment)     # 观察环境
    thought = think(observation, memory)   # 思考
    action = act(thought)                  # 执行动作
    memory.store(observation, action)      # 记录到记忆
    if evaluate(action) == "success":      # 评估结果
        task_complete = True
```

这就是 Anthropic 三 Agent 架构的底层逻辑。

---

## 三、为什么 2026 年是 Harness Engineering 元年？

### 3.1 行业数据

- **71%** 的组织已经在使用 AI Agent，但只有 **11%** 达到了生产级别（2026 年 Agentic Orchestration 报告）
- **73%** 的工程负责人承认团队几乎没有标准化的"黄金路径"（Harness 2026 年 3 月报告）
- **45%** 重度使用 AI 编码工具的团队感受到了开发加速，但下游流程跟不上（AI Velocity Paradox）

**这说明**：AI Agent 的能力已经够了，缺的是让它们在生产中可靠运行的"缰绳"。

### 3.2 大厂动作

| 公司 | 动作 | 时间 |
|------|------|------|
| **OpenAI** | 发表 Harness Engineering 文章，Codex 百万行实验 | 2026-02 |
| **Anthropic** | 三 Agent 架构设计博客，Claude Code 发布 | 2026-03 |
| **Martin Fowler** | Harness Engineering 系列文章，减摩擦五大模式 | 2026-03~04 |
| **ThoughtWorks** | Birgitta Böckeler 提出 Agent = Model + Harness | 2026-04 |
| **ByteDance** | DeerFlow 2.0 完全重写为超级 Agent 操作系统 | 2026-02 |
| **Microsoft** | AutoGen 54,500+ Stars，多 Agent 协作框架 | 持续增长 |
| **Harness.io** | Workday 选用 Harness 作为企业级 Agentic AI 平台 | 2026-03 |

### 3.3 一个判断

2015 年，Docker 和 Kubernetes 从"极客玩具"变成了"基础设施标准"。

2026 年，Harness Engineering 正在经历同样的拐点。

---

## 四、入门练习：你的第一个 Harness

不用复杂的东西。一个最简单的 Harness = 约束 + 工具 + 验证。

### 4.1 任务：让 AI 写一个安全的文件读取函数

**不用 Harness**：
> "写一个 Python 函数，读取文件内容"

AI 可能返回：
```python
def read_file(path):
    f = open(path)
    content = f.read()
    return content
```

问题：没有关闭文件、没有错误处理、没有路径校验。

**用 Harness**：
```
你是一位资深 Python 工程师。请完成以下任务：

【约束】
1. 必须使用 with 语句确保文件正确关闭
2. 必须处理 FileNotFoundError 和 PermissionError
3. 必须校验路径不能包含 ../ （防止路径穿越）
4. 文件大小不能超过 10MB

【工具】
- 可以使用 Python 标准库
- 不允许使用 os.system 或 subprocess

【验证】
请同时编写 4 个测试用例：
1. 正常读取
2. 文件不存在
3. 权限不足
4. 路径穿越攻击
```

AI 返回：
```python
import os
from pathlib import Path

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB

def read_file(path: str) -> str:
    """安全地读取文件内容"""
    # 路径校验（防止路径穿越）
    if "../" in path:
        raise ValueError("路径不能包含 ../")

    file_path = Path(path)

    # 检查文件是否存在
    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在: {path}")

    # 检查文件大小
    if file_path.stat().st_size > MAX_FILE_SIZE:
        raise ValueError(f"文件大小超过限制 ({MAX_FILE_SIZE} bytes)")

    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
    except PermissionError:
        raise PermissionError(f"没有权限读取文件: {path}")

# 测试用例
def test_read_file_normal():
    assert len(read_file("test.txt")) > 0

def test_read_file_not_found():
    import pytest
    with pytest.raises(FileNotFoundError):
        read_file("nonexistent.txt")

def test_read_file_permission_denied():
    import pytest
    with pytest.raises(PermissionError):
        read_file("/etc/shadow")

def test_read_file_path_traversal():
    import pytest
    with pytest.raises(ValueError):
        read_file("../../etc/passwd")
```

**看到了吗？同样的 AI，不同的 Harness，产出完全不同。**

约束让 AI 知道边界在哪里。工具让 AI 知道能用什么。验证让 AI 知道自己要被检查。

这就是 Harness Engineering 的本质。

---

## 五、本篇总结

- Harness Engineering 不是替代 Prompt Engineering，而是 **在它之上构建完整的执行环境**
- 七大组件：上下文交付、工具接口、规划产物、权限控制、记忆管理、验证沙箱、Agent 循环
- 2026 年是 Harness Engineering 元年，OpenAI、Anthropic、Martin Fowler 都在推动这个范式
- 一个简单的 Harness = 约束 + 工具 + 验证

**下一篇预告**：Multi-Agent 架构设计与主流框架选型。我们会深入对比 Anthropic 三 Agent、字节 DeerFlow 2.0、Microsoft AutoGen、LangGraph，给出选型矩阵。

---

*本文是"Harness Engineering：从小白到专家"系列第一篇。项目代码：GitHub 搜索 `awesome-harness-engineering`。*

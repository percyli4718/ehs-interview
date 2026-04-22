# Harness Engineering 入门（二）：Multi-Agent 架构设计与主流框架选型

> **系列导言**：这是"Harness Engineering：从小白到专家"系列的第二篇。第一篇介绍了 Harness Engineering 的核心理念和七大组件。本篇聚焦 Multi-Agent 架构设计和主流框架选型，帮你理解 2026 年最重要的 AI 工程趋势。

**系列路线**：
- [第一篇](01-从prompt到harness-engineering.md)：核心理念与七大组件
- **第二篇（本文）**：Multi-Agent 架构设计与主流框架选型
- 第三篇：生产级部署与安全治理
- 第四篇：从零到一构建 GraphRAG + Multi-Agent 系统

---

## 引言：单个 Agent 不够用了吗？

如果你让一个 Agent 做所有事情：

- 分析需求 → 制定计划 → 写代码 → 写测试 → 运行测试 → 修复 Bug → 写文档

它大概率会在某个环节翻车。不是因为模型不够强，而是因为 **上下文爆炸**。

一个 Agent 的上下文窗口再大（200K、1M tokens），当它要同时理解需求文档、代码库、测试用例、设计决策时，也会撑不住。

**解决方案：分工。**

就像公司里不是一个人做所有事，而是产品、设计、开发、测试各司其职。Multi-Agent 就是这个思路。

---

## 一、三种典型 Multi-Agent 架构

### 1.1 Anthropic 三 Agent Harness：规划-执行-评估

Anthropic 在 2026 年 3 月的工程博客《[Harness Design for Long-Running Application Development](https://www.anthropic.com/engineering/harness-design-long-running-apps)》中提出了经典架构：

```
                    ┌─────────────────┐
                    │    Planner      │  规划者：分解任务、制定策略
                    │  (规划/决策)     │  用最聪明但最慢的模型
                    └────────┬────────┘
                             │ 分发任务
                    ┌────────▼────────┐
                    │   Generator     │  生成者：执行具体任务
                    │  (执行/生成)     │  用较快但同样强的模型
                    └────────┬────────┘
                             │ 提交产出
                    ┌────────▼────────┐
                    │   Evaluator     │  评估者：验证质量、决定返工
                    │  (评估/把关)     │  用最聪明但最慢的模型
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │  通过？         │
                    └────────┬────────┘
                         否  │  是
                    ┌───────┘  │
                    │          ▼
                    ▼      Planner 决定下一步
              Generator 修正
```

**关键设计原则**：

1. **职责分离**：每个 Agent 只做一件事
2. **循环验证**：不通过就修正，直到通过
3. **长周期支持**：支持数小时的自主运行
4. **模型分层**：Planner/Evaluator 用最强模型（判断力），Generator 用较快模型（吞吐量）

**适合场景**：需要长时间自主运行的单一任务（如全栈应用开发、复杂报告生成）。

### 1.2 字节 DeerFlow 2.0：超级 Agent 操作系统

ByteDance 开源的 [DeerFlow 2.0](https://github.com/bytedance/deer-flow) 在 2026 年 2 月完全重写，从一个深度研究工具进化为通用 Agent 操作系统。

```
                    ┌─────────────────────────────┐
                    │       SuperAgent            │  顶层协调器
                    │  分析需求 → 拆解任务         │
                    └─────────────┬───────────────┘
                                  │ 并行分发
          ┌───────────────────────┼───────────────────────┐
          │                       │                       │
┌─────────▼─────────┐  ┌─────────▼─────────┐  ┌─────────▼─────────┐
│   Sub-Agent A     │  │   Sub-Agent B     │  │   Sub-Agent C     │
│   搜索 + 爬虫     │  │   数据分析         │  │   报告生成         │
│   (独立沙箱)      │  │   (独立沙箱)      │  │   (独立沙箱)      │
└─────────┬─────────┘  └─────────┬─────────┘  └─────────┬─────────┘
          │                       │                       │
          └───────────────────────┼───────────────────────┘
                                  │ 汇总结果
                    ┌─────────────▼───────────────┐
                    │      最终输出                │
                    │  SuperAgent 整合所有子结果    │
                    └─────────────────────────────┘
```

**核心特性**：

| 特性 | 说明 |
|------|------|
| 分层异步 | 顶层拆解 → 子 Agent 并行 → 汇总结果 |
| 沙箱隔离 | 每个子 Agent 独立 Docker 容器 |
| 持久记忆 | 跨会话保持记忆 |
| 可扩展技能 | 模块化插件（Coding、Research 等） |
| LangGraph | 有向图状态管理 |

**适合场景**：需要并行处理多个子任务的场景（如研究报告、竞品分析、多源数据采集）。

### 1.3 Microsoft AutoGen：多 Agent 对话

[AutoGen](https://github.com/microsoft/autogen)（54,500+ Stars）的思路是让多个 Agent **通过对话协作**。

```
┌──────────┐    ┌──────────┐    ┌──────────┐
│  Agent 1  │◄──►│  Agent 2  │◄──►│  Agent 3  │
│  产品经理  │    │  架构师   │    │  程序员   │
└──────────┘    └──────────┘    └──────────┘
       │                │               │
       └────────────────┼───────────────┘
                        │
              ┌─────────▼─────────┐
              │   User Proxy      │  人类代理
              │   (审批决策)      │
              └───────────────────┘
```

**特点**：
- Agent 之间通过消息对话沟通
- 每个 Agent 有独立的角色、技能、目标
- 人类可以作为 User Proxy 介入审批

**适合场景**：研究性场景、需要人类深度参与的协作流程。

### 1.4 NousResearch Hermes Agent：自进化 Multi-Agent

[NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent)（2026 年 2 月发布，MIT 协议）提出了一个独特的范式：**自进化 AI Agent**。它不是单纯的 Multi-Agent 编排框架，而是一个内建学习循环的 Agent 系统。

```
用户交互 → Agent 执行 → 经验提取 → 技能注册
    ↑                               │
    │         ┌─────────────────────┘
    │         ↓
    │    技能自优化（DSPy + GEPA）
    │         ↓
    │    改进后的技能
    └─────────┘
```

**核心特性**：

| 特性 | 说明 |
|------|------|
| **学习循环** | 从经验中创建技能，在使用中自我改进 |
| **技能系统** | 符合 [agentskills.io](https://agentskills.io) 开放标准 |
| **持久记忆** | FTS5 全文搜索 + LLM 总结，跨会话回忆 |
| **子 Agent 派发** | 生成隔离子 Agent 处理并行工作流 |
| **多平台网关** | Telegram、Discord、Slack、WhatsApp、Signal |
| **模型无关** | 支持 OpenRouter 200+ 模型，无供应商锁定 |
| **Cron 调度** | 内置调度器，自然语言定义定时任务 |
| **6 种终端后端** | 本地、Docker、SSH、Daytona、Singularity、Modal |

**与其他框架的区别**：

| 维度 | Hermes Agent | 传统框架 |
|------|-------------|---------|
| 改进方式 | 自动学习循环 | 人工调参 |
| 状态持久化 | 内建（会话搜索） | 外部数据库 |
| 技能管理 | 自动创建 + 自优化 | 手动编写 |
| 部署 | $5 VPS 即可运行 | 通常需要云服务 |
| 跨平台 | 多消息平台统一网关 | 单一接口 |

**适合场景**：需要 Agent 持续学习、跨会话保持记忆、自改进技能的场景。

**知其所以然**：Hermes Agent 的学习循环解决了一个根本问题——传统 Agent 每次对话都是"从零开始"。Hermes 把经验编码为可复用的技能文件，下次对话时自动注入，形成"越用越聪明"的正反馈。配合 ICLR 2026 Oral 的 [hermes-agent-self-evolution](https://github.com/NousResearch/hermes-agent) 项目（用 DSPy + GEPA 自动优化技能、Prompt 和 Agent 本身），这是目前开源社区中最接近"自进化 Agent"的实现。

---

## 二、架构对比与选型矩阵

| 维度 | Anthropic 三 Agent | DeerFlow 2.0 | AutoGen | LangGraph | Hermes Agent |
|------|-------------------|-------------|---------|-----------|-------------|
| **核心模式** | 角色分工 | 分层并行 | 对话协作 | 状态图编排 | 自进化 + 子 Agent |
| **上下文管理** | 每个 Agent 独立 | 共享状态 + 局部上下文 | 消息历史 | Graph State | 技能注入 + 会话搜索 |
| **验证机制** | Evaluator 循环 | 顶层汇总 | 人类审批 | 自定义节点 | 技能自优化 |
| **沙箱支持** | 无 | Docker 隔离 | 无 | 无 | Docker/SSH/Modal |
| **长周期任务** | 支持（数小时） | 支持 | 有限 | 支持 | 支持（Cron + 子 Agent） |
| **并行执行** | 有限 | 原生支持 | 有限 | 支持 | 子 Agent 派发 |
| **学习循环** | 无 | 无 | 无 | 无 | 内建 |
| **学习曲线** | 低 | 中 | 高 | 中 | 低 |
| **生产就绪** | 是 | 是 | 实验性 | 是 | 是 |
| **GitHub Stars** | — | 快速增长 | 54,500+ | 8,200+ | 108,000+ |

### 选型决策树

```
你的任务特征是什么？
│
├── 需要长时间自主运行（>1 小时）？
│   ├── 是 → Anthropic 三 Agent 模式
│   └── 否 ↓
│
├── 需要并行处理多个独立子任务？
│   ├── 是 → DeerFlow 2.0 或 LangGraph
│   └── 否 ↓
│
├── 需要人类深度参与审批？
│   ├── 是 → AutoGen（User Proxy）
│   └── 否 ↓
│
└── 需要灵活的工作流编排？
    └── LangGraph（有向图状态机）
```

---

## 三、深入理解：为什么分工能提升质量？

### 3.1 上下文窗口的经济账

假设一个全栈开发任务需要理解：
- 需求文档：2,000 tokens
- 现有代码库：50,000 tokens
- 设计规范：5,000 tokens
- 测试用例：10,000 tokens
- 生成的代码：30,000 tokens
- 运行日志：5,000 tokens

**总计：102,000 tokens**。这已经接近很多模型的上下文窗口极限。

但如果分工：
- Planner 只看需求文档 + 设计规范 = 7,000 tokens
- Generator 只看相关代码片段 = 20,000 tokens
- Evaluator 只看生成的代码 + 测试用例 = 40,000 tokens

**每个 Agent 的上下文都在舒适区内**，表现自然更好。

### 3.2 评估者效应

心理学中有一个概念叫"评估者效应"：**同一个人既当选手又当裁判时，判断会偏宽松。**

LLM 也是如此。让同一个模型既生成代码又检查代码，它倾向于认为自己写的代码没问题。

把生成和评估分离，让不同的 Agent（甚至不同的模型）来做，质量会显著提升。

这就是 Anthropic 三 Agent 架构的深层逻辑。

---

## 四、实战：用 LangGraph 构建你的第一个 Multi-Agent

LangGraph 是 2026 年最适合生产环境的多 Agent 编排框架。我们用它来构建一个"需求分析 → 代码生成 → 测试验证"的三 Agent 流程。

### 4.1 安装

```bash
pip install langgraph langchain-openai
```

### 4.2 定义状态

```python
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

class AgentState(TypedDict):
    task: str              # 用户输入的任务
    plan: Optional[str]    # Planner 的计划
    code: Optional[str]    # Generator 的代码
    test_result: Optional[str]  # Evaluator 的结果
    iteration: int         # 当前迭代次数
    max_iterations: int    # 最大迭代次数
```

### 4.3 定义三个 Agent 节点

```python
from langchain_openai import ChatOpenAI

planner_llm = ChatOpenAI(model="gpt-4o")    # 聪明但较慢
generator_llm = ChatOpenAI(model="gpt-4o-mini")  # 快速
evaluator_llm = ChatOpenAI(model="gpt-4o")  # 聪明但较慢

def planner_node(state: AgentState) -> dict:
    """规划者：分解任务，生成实现计划"""
    prompt = f"""你是技术架构师。请为以下任务制定实现计划：

任务：{state['task']}

请输出：
1. 技术方案（100字以内）
2. 实现步骤（3-5步）
3. 每个步骤的验证标准"""

    response = planner_llm.invoke(prompt)
    return {"plan": response.content, "iteration": 0}

def generator_node(state: AgentState) -> dict:
    """生成者：根据计划生成代码"""
    prompt = f"""你是资深程序员。请根据以下计划实现代码：

计划：
{state['plan']}

要求：
- 使用 Python
- 包含完整的类型注解
- 包含 docstring
- 包含错误处理"""

    response = generator_llm.invoke(prompt)
    return {"code": response.content}

def evaluator_node(state: AgentState) -> dict:
    """评估者：检查代码质量"""
    prompt = f"""你是代码审查员。请审查以下代码是否符合计划要求：

计划：
{state['plan']}

代码：
{state['code']}

请从以下维度评分（1-10）：
1. 是否实现了计划中的所有步骤？
2. 错误处理是否完善？
3. 代码是否可读？

最后给出结论：PASS（通过）或 FAIL（需要修改）"""

    response = evaluator_llm.invoke(prompt)
    return {"test_result": response.content}
```

### 4.4 构建工作流图

```python
def should_retry(state: AgentState) -> str:
    """决定是否需要重新生成"""
    if "FAIL" in state.get("test_result", ""):
        if state["iteration"] < state["max_iterations"]:
            return "regenerate"
    return "done"

# 构建图
workflow = StateGraph(AgentState)

# 添加节点
workflow.add_node("planner", planner_node)
workflow.add_node("generator", generator_node)
workflow.add_node("evaluator", evaluator_node)

# 设置入口
workflow.set_entry_point("planner")

# 添加边
workflow.add_edge("planner", "generator")
workflow.add_edge("generator", "evaluator")

# 条件边
workflow.add_conditional_edges(
    "evaluator",
    should_retry,
    {
        "regenerate": "generator",  # 不通过，重新生成
        "done": END                  # 通过，结束
    }
)

# 编译
app = workflow.compile()
```

### 4.5 运行

```python
result = app.invoke({
    "task": "写一个函数，安全地读取 JSON 配置文件",
    "max_iterations": 3,
    "iteration": 0,
})

print("=== 计划 ===")
print(result["plan"])
print("\n=== 代码 ===")
print(result["code"])
print("\n=== 评估结果 ===")
print(result["test_result"])
```

这就是一个完整的三 Agent Harness。Planner 制定计划，Generator 生成代码，Evaluator 评估质量。如果不通过，Generator 重新生成，直到通过或达到最大迭代次数。

---

## 五、常见问题

### Q: 我需要几个模型？

不一定。你可以用同一个模型跑三个 Agent，只要上下文隔离。但如果你有性能需求，可以：
- Planner/Evaluator 用强模型（GPT-4o, Claude Opus）
- Generator 用快模型（GPT-4o-mini, Claude Sonnet）

### Q: 如果 Evaluator 总是说不通过怎么办？

设置最大迭代次数（如 3-5 次），超过后强制终止，记录失败原因，转人工处理。

### Q: 这和普通的 Pipeline 有什么区别？

Pipeline 是单向的：A → B → C。Multi-Agent Harness 有**反馈回路**：C 不通过可以回到 B。这就是为什么它比 Pipeline 更适合不确定性的 AI 任务。

### Q: 框架（Framework）、运行时（Runtime）和 Harness 有什么区别？

LangChain CEO Harrison Chase 在 2026 年的一篇 [LinkedIn 文章](https://www.linkedin.com/posts/harrison-chase-961287118_agent-framework-vs-runtime-vs-harness-activity-7387885717261078529-_Mn_) 中做了区分：

- **Framework**：构建 Agent 的工具（LangChain、AutoGen）。关注"怎么搭建"
- **Runtime**：Agent 运行的环境。关注"在哪里跑"
- **Harness**：控制 Agent 行为的结构（约束、验证、路由）。关注"怎么跑得好"

三者的关系：Framework 搭建 Agent → Runtime 承载运行 → Harness 控制质量。**大多数生产环境问题出在 Harness 层，不在 Framework 层。**

---

## 六、本篇总结

- Multi-Agent 的核心价值是**上下文隔离**和**评估者效应**
- 四种典型架构：Anthropic 三 Agent（角色分工）、DeerFlow（分层并行）、AutoGen（对话协作）、**Hermes Agent（自进化 + 子 Agent 派发）**
- **框架 vs 运行时 vs Harness**：大多数生产问题出在 Harness 层
- LangGraph 是最适合生产环境的多 Agent 编排框架
- 选型取决于任务特征：长周期 → 三 Agent，并行 → DeerFlow，人类参与 → AutoGen，灵活编排 → LangGraph，持续学习 → Hermes Agent

**下一篇预告**：生产级部署与安全治理。我们会讨论如何把 Multi-Agent 系统部署到生产环境，包括安全策略、监控、降级、成本控制。

---

*本文是"Harness Engineering：从小白到专家"系列第二篇。参考：[Anthropic Harness Design](https://www.anthropic.com/engineering/harness-design-long-running-apps)、[DeerFlow 2.0](https://github.com/bytedance/deer-flow)、[AutoGen](https://github.com/microsoft/autogen)、[LangGraph](https://github.com/langchain-ai/langgraph)、[NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent)、[Harrison Chase: Framework vs Runtime vs Harness](https://www.linkedin.com/posts/harrison-chase-961287118_agent-framework-vs-runtime-vs-harness-activity-7387885717261078529-_Mn_)。*

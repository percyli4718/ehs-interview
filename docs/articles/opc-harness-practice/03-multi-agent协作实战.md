# 一人公司 AI 自动化（三）：Multi-Agent 协作实战 —— 让多个 Agent 协同工作

> **系列导言**：这是"一人公司 OPC 的 Harness Engineering 实战"系列第三篇。前两篇完成了商业规划和基础设施搭建。本篇进入核心环节：让多个 Agent 协同工作，完成从客户沟通到方案交付的完整流程。

**系列路线**：
- [第一篇](01-一人公司为什么需要harness-engineering.md)：商业视角与路线图
- [第二篇](02-手把手搭建AI自动化基础设施.md)：工具链搭建
- **第三篇（本文）**：Multi-Agent 协作实战
- 第四篇：长时间任务与生产级运维

---

## 引言：单个 Agent 做不了完整业务

你的客户发来一条消息：

> "我们需要一个智能客服系统，能自动回答客户常见问题，复杂问题转人工。预算 5 万，两周交付。"

如果你只有一个 Agent，你会让它："帮我做个方案"。然后它给你一段文字，里面可能有：
- 不切实际的技术选型
- 遗漏了关键需求
- 没有考虑预算约束
- 没有交付计划

**但如果你有多个 Agent 分工协作：**

1. **需求分析师 Agent**：拆解客户需求，生成需求文档
2. **架构师 Agent**：根据需求设计技术方案
3. **成本评估 Agent**：评估方案成本是否在预算内
4. **方案撰写 Agent**：整合所有信息，生成最终方案
5. **审查 Agent**：检查方案质量

每个 Agent 只专注自己的领域，结果汇总后，质量远超单个 Agent。

这就是 Multi-Agent 协作的价值。

---

## 一、架构设计：项目交付流水线

```
客户消息
    ↓
┌──────────────────────────────────────────────────┐
│             项目交付流水线                         │
│                                                   │
│  ┌─────────────┐                                  │
│  │ 需求分析师   │  输入: 客户原始消息               │
│  │ Analyst      │  输出: 需求文档(JSON)             │
│  └──────┬──────┘                                  │
│         ↓                                         │
│  ┌─────────────┐                                  │
│  │  架构师      │  输入: 需求文档                   │
│  │ Architect    │  输出: 技术方案(JSON)             │
│  └──────┬──────┘                                  │
│         ↓                                         │
│  ┌─────────────┐    ┌─────────────┐               │
│  │  成本评估    │    │  风险评估    │  ← 并行        │
│  │ CostAgent    │    │  RiskAgent   │               │
│  └──────┬──────┘    └──────┬──────┘               │
│         ↓                  ↓                       │
│  ┌────────────────────────────┐                    │
│  │      方案撰写               │  汇总所有输入        │
│  │    ProposalWriter          │  输出: 方案文档      │
│  └──────────┬─────────────────┘                    │
│             ↓                                      │
│  ┌──────────────────────┐                          │
│  │    审查者             │                          │
│  │    Reviewer           │  通过? → 交付给客户       │
│  └──────────┬───────────┘  不通过? → 退回修改        │
│             ↓                                      │
│  最终方案（PDF/Markdown）                           │
└──────────────────────────────────────────────────┘
```

---

## 二、实现：用 LangGraph 构建完整流水线

### 2.1 定义状态

```python
# agents/project_delivery.py
from typing import TypedDict, Optional, List
from datetime import datetime

class ProjectState(TypedDict):
    # 输入
    customer_message: str        # 客户原始消息
    budget: float                # 预算
    deadline: str                # 交付期限

    # 各 Agent 产出
    requirements: Optional[dict]     # 需求文档
    architecture: Optional[dict]     # 技术方案
    cost_estimate: Optional[dict]    # 成本评估
    risk_assessment: Optional[dict]  # 风险评估
    proposal: Optional[str]          # 最终方案

    # 流程控制
    review_result: Optional[str]     # 审查结果
    review_comments: Optional[str]   # 审查意见
    iteration: int                   # 当前迭代次数
    max_iterations: int              # 最大迭代次数
    status: str                      # 流程状态: planning / drafting / reviewing / done / failed
```

### 2.2 实现各个 Agent 节点

```python
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END

# 模型分层：规划/审查用强模型，执行用快模型
smart_llm = ChatOpenAI(model="gpt-4o")
fast_llm = ChatOpenAI(model="gpt-4o-mini")

class ProjectDeliveryPipeline:
    def __init__(self):
        self.graph = self._build_graph()

    def _build_graph(self):
        workflow = StateGraph(ProjectState)

        # 添加所有 Agent 节点
        workflow.add_node("analyst", self.analyst_node)
        workflow.add_node("architect", self.architect_node)
        workflow.add_node("cost_agent", self.cost_node)
        workflow.add_node("risk_agent", self.risk_node)
        workflow.add_node("writer", self.writer_node)
        workflow.add_node("reviewer", self.reviewer_node)
        workflow.add_node("revision", self.revision_node)

        # 设置入口
        workflow.set_entry_point("analyst")

        # 线性流程
        workflow.add_edge("analyst", "architect")

        # 并行分支：架构完成后，成本评估和风险评估并行
        workflow.add_edge("architect", "cost_agent")
        workflow.add_edge("architect", "risk_agent")

        # 两个并行节点都完成后，进入方案撰写
        workflow.add_edge("cost_agent", "writer")
        workflow.add_edge("risk_agent", "writer")

        # 审查
        workflow.add_edge("writer", "reviewer")

        # 条件分支：审查通过则完成，不通过则退回修改
        workflow.add_conditional_edges(
            "reviewer",
            self._review_decision,
            {
                "pass": END,
                "revise": "revision",
                "fail": END,
            }
        )

        # 修改后回到审查
        workflow.add_edge("revision", "reviewer")

        return workflow.compile()

    async def analyst_node(self, state: ProjectState) -> dict:
        """需求分析师：从客户消息中提取需求"""
        prompt = f"""你是资深需求分析师。请分析以下客户需求：

客户消息：{state['customer_message']}
预算：{state['budget']}元
交付期限：{state['deadline']}

请输出 JSON 格式的需求文档：
{{
  "functional_requirements": ["功能需求列表"],
  "non_functional_requirements": ["非功能需求：性能、安全、可用性等"],
  "constraints": ["约束条件"],
  "assumptions": ["假设条件"],
  "open_questions": ["需要进一步确认的问题"]
}}

只输出 JSON，不要其他内容。"""

        response = await smart_llm.ainvoke(prompt)
        import json
        requirements = json.loads(response.content)

        return {
            "requirements": requirements,
            "status": "planning"
        }

    async def architect_node(self, state: ProjectState) -> dict:
        """架构师：根据需求设计技术方案"""
        prompt = f"""你是资深系统架构师。请根据以下需求设计技术方案：

需求文档：
{state['requirements']}

请输出 JSON 格式的技术方案：
{{
  "architecture": "整体架构描述",
  "tech_stack": ["技术选型列表"],
  "components": ["核心组件"],
  "data_flow": "数据流描述",
  "security": "安全设计",
  "timeline": ["里程碑计划"]
}}

只输出 JSON，不要其他内容。"""

        response = await smart_llm.ainvoke(prompt)
        import json
        architecture = json.loads(response.content)

        return {"architecture": architecture}

    async def cost_node(self, state: ProjectState) -> dict:
        """成本评估：评估方案是否在预算内"""
        prompt = f"""你是项目经理。请评估以下方案的成本：

需求：{state['requirements']}
架构：{state['architecture']}
客户预算：{state['budget']}元

请输出 JSON 格式的成本评估：
{{
  "estimated_cost": 估算金额,
  "breakdown": {{
    "development": 开发成本,
    "infrastructure": 基础设施成本,
    "maintenance": 维护成本
  }},
  "within_budget": true/false,
  "cost_saving_suggestions": ["节省成本的建议"]
}}

只输出 JSON。"""

        response = await fast_llm.ainvoke(prompt)
        import json
        cost = json.loads(response.content)

        return {"cost_estimate": cost}

    async def risk_node(self, state: ProjectState) -> dict:
        """风险评估：识别项目风险"""
        prompt = f"""你是风险管理专家。请评估以下项目的风险：

需求：{state['requirements']}
架构：{state['architecture']}
交付期限：{state['deadline']}

请输出 JSON 格式的风险评估：
{{
  "risks": [
    {{"name": "风险名称", "level": "高/中/低", "mitigation": "缓解措施"}}
  ],
  "overall_risk": "高/中/低",
  "recommendations": ["建议"]
}}

只输出 JSON。"""

        response = await fast_llm.ainvoke(prompt)
        import json
        risk = json.loads(response.content)

        return {"risk_assessment": risk}

    async def writer_node(self, state: ProjectState) -> dict:
        """方案撰写：整合所有信息生成最终方案"""
        prompt = f"""你是资深方案顾问。请整合以下信息生成客户方案：

需求分析：
{state['requirements']}

技术方案：
{state['architecture']}

成本评估：
{state['cost_estimate']}

风险评估：
{state['risk_assessment']}

请生成一份专业的 Markdown 格式方案文档，包含：
1. 项目概述
2. 需求分析总结
3. 技术解决方案
4. 项目计划与里程碑
5. 报价与付款方式
6. 风险说明与缓解措施
7. 售后服务
8. 下一步行动

要求：
- 语言专业、简洁
- 技术方案用非技术人员也能理解的语言
- 报价清晰、透明"""

        response = await smart_llm.ainvoke(prompt)
        return {"proposal": response.content, "status": "drafting"}

    async def reviewer_node(self, state: ProjectState) -> dict:
        """审查者：检查方案质量"""
        prompt = f"""你是项目总监。请审查以下方案：

客户需求：{state['customer_message']}
客户预算：{state['budget']}元

方案内容：
{state['proposal']}

请从以下维度评分（1-10）：
1. 是否完整回应了客户需求？
2. 技术方案是否可行？
3. 报价是否在预算内？
4. 语言是否专业？
5. 是否有遗漏或矛盾？

给出结论：
- PASS（通过，可以交付客户）
- REVISE（需要修改，说明具体修改意见）
- FAIL（严重问题，需要重新制定方案）"""

        response = await smart_llm.ainvoke(prompt)
        return {
            "review_result": response.content,
            "status": "reviewing"
        }

    async def revision_node(self, state: ProjectState) -> dict:
        """修改者：根据审查意见修改方案"""
        prompt = f"""请根据以下审查意见修改方案：

审查意见：
{state['review_result']}

原方案：
{state['proposal']}

请修改方案并输出完整的修改后版本。"""

        response = await smart_llm.ainvoke(prompt)
        return {
            "proposal": response.content,
            "iteration": state["iteration"] + 1
        }

    def _review_decision(self, state: ProjectState) -> str:
        """审查决策：解析审查结果"""
        result = state.get("review_result", "")
        iteration = state.get("iteration", 0)
        max_iter = state.get("max_iterations", 3)

        if "PASS" in result:
            return "pass"
        elif "REVISE" in result and iteration < max_iter:
            return "revise"
        else:
            return "fail"

    async def run(self, customer_message: str, budget: float, deadline: str) -> dict:
        """运行完整的项目交付流水线"""
        result = await self.graph.ainvoke({
            "customer_message": customer_message,
            "budget": budget,
            "deadline": deadline,
            "requirements": None,
            "architecture": None,
            "cost_estimate": None,
            "risk_assessment": None,
            "proposal": None,
            "review_result": None,
            "review_comments": None,
            "iteration": 0,
            "max_iterations": 3,
            "status": "planning",
        })
        return result
```

### 2.3 使用示例

```python
# 使用示例
pipeline = ProjectDeliveryPipeline()

result = await pipeline.run(
    customer_message="我们需要一个智能客服系统，能自动回答常见问题，复杂问题转人工。预算 5 万，两周交付。",
    budget=50000,
    deadline="2026-05-05"
)

if result["status"] == "reviewing" and "PASS" in result.get("review_result", ""):
    print("✅ 方案通过审查！")
    print(result["proposal"])
else:
    print("❌ 方案未通过审查")
    print(result.get("review_result"))
```

---

## 三、关键设计决策

### 3.1 为什么用 LangGraph 而不是简单函数调用？

LangGraph 提供了三个关键能力：

1. **状态管理**：整个流程的状态在一个 TypedDict 中，每个节点的输入输出类型明确
2. **条件分支**：审查不通过可以自动退回修改，最多 N 次迭代
3. **可视化**：LangGraph 可以自动生成流程图，方便调试

### 3.2 为什么成本和风险评估要并行？

因为它们之间没有依赖关系。并行执行可以节省时间：

```
架构师完成后
    ├── 成本评估（独立）
    └── 风险评估（独立）
          ↓
    都完成后 → 方案撰写
```

### 3.3 模型分层策略

| Agent | 模型 | 原因 |
|-------|------|------|
| 需求分析师 | GPT-4o | 需要理解力 |
| 架构师 | GPT-4o | 需要判断力 |
| 成本评估 | GPT-4o-mini | 简单计算，快模型即可 |
| 风险评估 | GPT-4o-mini | 模式识别，快模型即可 |
| 方案撰写 | GPT-4o | 需要写作质量 |
| 审查者 | GPT-4o | 需要判断力 |

**成本优化**：6 次调用中，2 次用便宜模型，4 次用强模型。整体成本降低约 30%。

---

## 四、扩展：更多 Agent 场景

### 4.1 内容生产流水线

```
选题 Agent → 写作 Agent → 编辑 Agent → SEO 优化 Agent → 发布 Agent
```

### 4.2 代码开发流水线

```
需求 Agent → 设计 Agent → 编码 Agent → 测试 Agent → Review Agent → 部署 Agent
```

### 4.3 客户服务流水线

```
接待 Agent → 分类 Agent → 解决 Agent → 满意度 Agent → CRM 更新 Agent
```

每种流水线的 Agent 组合不同，但架构模式相同。

---

## 六、扩展：Hermes Agent 与 Anthropic Managed Agents 的 Multi-Agent 模式

除了上面用 LangGraph 自建的方式，还有两种生产级的 Multi-Agent 方案值得了解。

### 6.1 Hermes Agent：自进化 Multi-Agent

[NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent) 提出了独特的自进化范式：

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

与传统 Multi-Agent 框架的区别：

| 维度 | Hermes Agent | 传统框架（LangGraph/AutoGen） |
|------|-------------|---------------------------|
| 改进方式 | 自动学习循环 | 人工调参 |
| 状态持久化 | 内建（会话搜索） | 外部数据库 |
| 技能管理 | 自动创建 + 自优化 | 手动编写 |
| 跨会话记忆 | FTS5 + LLM 总结 | 无 |

**在一人公司中的应用**：项目交付流水线可以注册为技能，每次交付后记录反馈，下次类似项目自动注入之前学到的经验。

### 6.2 Anthropic Claude Managed Agents：生产级托管

2026 年 4 月 8 日，Anthropic 推出了 [Claude Managed Agents](https://www.linkedin.com/posts/arunachalam-k-7913871b7_claude-managed-agents-now-in-public-beta-activity-7447836560957308929-N4Dx) 公开测试版，提供：

- **预构建 Agent Harness**：处理"感知 → 推理 → 行动 → 记忆"完整循环
- **安全沙箱环境**：Agent 在隔离环境中运行
- **内置 OAuth 和凭证保险箱**：安全凭证管理
- **版本管理与 CI/CD**：Agent 配置版本化，支持灰度发布和回滚

```python
# 伪代码：Claude Managed Agents API
from anthropic import Anthropic

client = Anthropic()

agent = client.beta.agents.create(
    name="proposal-agent",
    model="claude-sonnet-4-20260213",
    system_prompt="你是资深方案顾问...",
    tools=[search_documents, generate_report],
    memory_enabled=True
)

run = client.beta.agents.runs.create(
    agent_id=agent.id,
    input="分析客户需求并生成方案...",
    timeout_seconds=3600
)
```

**选型建议**：

| 方案 | 运维成本 | 数据安全 | 学习曲线 | 适合场景 |
|------|---------|---------|---------|---------|
| LangGraph 自建 | 高 | 完全本地 | 中 | 深度定制、数据敏感 |
| Hermes Agent | 低（$5 VPS） | 本地 | 低 | 快速启动、自进化 |
| Managed Agents | 零 | 经过 Anthropic | 低 | 零运维、快速验证 |

---

## 七、本篇总结

- Multi-Agent 协作的核心是**分工 + 状态传递 + 循环验证**
- LangGraph 提供了状态管理、条件分支、可视化三大能力
- 模型分层策略可以降低成本 30%
- 同一种架构模式可以复用于内容生产、代码开发、客户服务等多种场景
- **扩展方案**：Hermes Agent 提供自进化 Multi-Agent 模式，Anthropic Claude Managed Agents 提供零运维生产级托管

**下一篇预告**：长时间任务与生产级运维。让系统 7×24 自主运行，你只需要处理例外。

---

*本文是"一人公司 OPC 的 Harness Engineering 实战"系列第三篇。参考：[Anthropic Harness Design](https://www.anthropic.com/engineering/harness-design-long-running-apps)、[LangGraph 文档](https://github.com/langchain-ai/langgraph)、[Martin Fowler Feedback Flywheel](https://martinfowler.com/articles/reduce-friction-ai/)、[NousResearch Hermes Agent](https://github.com/nousresearch/hermes-agent)、[Anthropic Claude Managed Agents](https://www.linkedin.com/posts/arunachalam-k-7913871b7_claude-managed-agents-now-in-public-beta-activity-7447836560957308929-N4Dx)。*

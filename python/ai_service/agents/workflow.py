"""
LangGraph 工作流
Multi-Agent 编排核心 - 四级 Agent 实现

四级 Agent:
1. 风险感知 Agent - 传感器数据分析、事故类型识别
2. 预案检索 Agent - 调用 GraphRAG 检索应急预案
3. 路径规划 Agent - 计算最优疏散/救援路径
4. 资源调度 Agent - 生成资源调度清单
"""
import logging
from typing import Literal
from langgraph.graph import StateGraph, END
from ai_service.agents.state import AgentState, TaskState, STATE_TRANSITIONS
from ai_service.agents.supervisor import supervisor_node
from ai_service.agents.risk_perception_agent import risk_perception_node
from ai_service.agents.plan_retrieval_agent import plan_retrieval_node
from ai_service.agents.path_planning_agent import path_planning_node
from ai_service.agents.resource_dispatch_agent import resource_dispatch_node

logger = logging.getLogger(__name__)


# ============ 占位 Agent 节点（保留用于兼容） ============

def perception_node(state: AgentState) -> AgentState:
    """
    感知节点（占位实现，兼容旧流程）

    职责：环境感知，信息收集
    """
    logger.info(f"[{state['task_id']}] Perception node called")
    return {
        **state,
        "current_state": TaskState.DECIDING,
        "messages": [*state["messages"], "Perception completed"]
    }


def decision_node(state: AgentState) -> AgentState:
    """
    决策节点（占位实现，兼容旧流程）

    职责：决策制定，方案选择
    """
    logger.info(f"[{state['task_id']}] Decision node called")
    return {
        **state,
        "current_state": TaskState.EXECUTING,
        "messages": [*state["messages"], "Decision made"]
    }


def execution_node(state: AgentState) -> AgentState:
    """
    执行节点（占位实现，兼容旧流程）

    职责：任务执行，结果返回
    """
    logger.info(f"[{state['task_id']}] Execution node called")
    return {
        **state,
        "current_state": TaskState.COMPLETED,
        "messages": [*state["messages"], "Execution completed"]
    }


# ============ 四级 Agent 工作流构建 ============

def build_agent_workflow() -> StateGraph:
    """
    构建 Agent 工作流

    支持两种流程：
    1. 旧流程：PENDING -> PERCEIVING -> DECIDING -> EXECUTING -> COMPLETED
    2. 新流程（四级 Agent）：PENDING -> RISK_PERCEPTION -> PLAN_RETRIEVAL -> PATH_PLANNING -> RESOURCE_DISPATCH -> COMPLETED

    Returns:
        编译后的 LangGraph 工作流
    """
    # 创建图
    workflow = StateGraph(AgentState)

    # 添加节点（四级 Agent + 兼容旧节点）
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("risk_perception", risk_perception_node)
    workflow.add_node("plan_retrieval", plan_retrieval_node)
    workflow.add_node("path_planning", path_planning_node)
    workflow.add_node("resource_dispatch", resource_dispatch_node)
    # 兼容旧节点
    workflow.add_node("perception_agent", perception_node)
    workflow.add_node("decision_agent", decision_node)
    workflow.add_node("execution_agent", execution_node)

    # 设置入口点
    workflow.set_entry_point("supervisor")

    # 条件路由：根据当前状态路由到下一个节点
    def route_by_state(state: AgentState) -> Literal[
        "risk_perception", "plan_retrieval", "path_planning", "resource_dispatch",
        "perception_agent", "decision_agent", "execution_agent",
        "__end__"
    ]:
        """根据状态路由到下一个节点"""
        current = state["current_state"]

        # 四级 Agent 业务状态路由
        if current == TaskState.RISK_PERCEPTION:
            return "risk_perception"
        elif current == TaskState.PLAN_RETRIEVAL:
            return "plan_retrieval"
        elif current == TaskState.PATH_PLANNING:
            return "path_planning"
        elif current == TaskState.RESOURCE_DISPATCH:
            return "resource_dispatch"
        # 兼容旧状态路由
        elif current == TaskState.PERCEIVING:
            return "perception_agent"
        elif current == TaskState.DECIDING:
            return "decision_agent"
        elif current == TaskState.EXECUTING:
            return "execution_agent"
        else:
            return "__end__"

    # 添加条件边
    workflow.add_conditional_edges(
        "supervisor",
        route_by_state,
        {
            "risk_perception": "risk_perception",
            "plan_retrieval": "plan_retrieval",
            "path_planning": "path_planning",
            "resource_dispatch": "resource_dispatch",
            "perception_agent": "perception_agent",
            "decision_agent": "decision_agent",
            "execution_agent": "execution_agent",
            "__end__": END,
        }
    )

    # 添加节点间的边（完成后的状态转移）
    # 四级 Agent 回边到 supervisor 进行下一轮路由
    workflow.add_edge("risk_perception", "supervisor")
    workflow.add_edge("plan_retrieval", "supervisor")
    workflow.add_edge("path_planning", "supervisor")
    workflow.add_edge("resource_dispatch", "supervisor")
    # 兼容旧节点回边
    workflow.add_edge("perception_agent", "supervisor")
    workflow.add_edge("decision_agent", "supervisor")
    workflow.add_edge("execution_agent", "supervisor")

    # 编译工作流
    return workflow.compile()


# ============ 便捷函数 ============

def create_four_level_agent_workflow():
    """
    创建四级 Agent 工作流（便捷函数）

    返回编译后的工作流，可直接调用 invoke() 方法。

    Returns:
        编译后的 StateGraph

    Example:
        >>> workflow = create_four_level_agent_workflow()
        >>> result = workflow.invoke(initial_state)
    """
    return build_agent_workflow()

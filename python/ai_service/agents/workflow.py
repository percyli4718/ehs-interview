"""
LangGraph 工作流搭建
Multi-Agent 编排核心
"""
import logging
from typing import Literal
from langgraph.graph import StateGraph, END
from ai_service.agents.state import AgentState, TaskState, STATE_TRANSITIONS
from ai_service.agents.supervisor import supervisor_node

logger = logging.getLogger(__name__)


# ============ 占位 Agent 节点（后续实现） ============

def perception_node(state: AgentState) -> AgentState:
    """
    感知节点（占位实现）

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
    决策节点（占位实现）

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
    执行节点（占位实现）

    职责：任务执行，结果返回
    """
    logger.info(f"[{state['task_id']}] Execution node called")
    return {
        **state,
        "current_state": TaskState.COMPLETED,
        "messages": [*state["messages"], "Execution completed"]
    }


# ============ 工作流构建 ============

def build_agent_workflow() -> StateGraph:
    """
    构建 Agent 工作流

    Returns:
        编译后的 LangGraph 工作流
    """
    # 创建图
    workflow = StateGraph(AgentState)

    # 添加节点
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("perception_agent", perception_node)
    workflow.add_node("decision_agent", decision_node)
    workflow.add_node("execution_agent", execution_node)

    # 设置入口点
    workflow.set_entry_point("supervisor")

    # 条件路由：根据当前状态路由到下一个节点
    def route_by_state(state: AgentState) -> Literal["perception_agent", "decision_agent", "execution_agent", "__end__"]:
        """根据状态路由到下一个节点"""
        current = state["current_state"]

        if current == TaskState.PERCEIVING:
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
            "perception_agent": "perception_agent",
            "decision_agent": "decision_agent",
            "execution_agent": "execution_agent",
            "__end__": END,
        }
    )

    # 添加节点间的边（完成后的状态转移）
    workflow.add_edge("perception_agent", "supervisor")
    workflow.add_edge("decision_agent", "supervisor")
    workflow.add_edge("execution_agent", "supervisor")

    # 编译工作流
    return workflow.compile()

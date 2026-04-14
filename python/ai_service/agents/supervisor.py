"""
Supervisor 节点
负责状态路由和迭代计数
"""
import logging
from ai_service.agents.state import AgentState, TaskState, validate_transition

logger = logging.getLogger(__name__)

MAX_ITERATIONS = 10  # 防止无限循环


def supervisor_node(state: AgentState) -> AgentState:
    """
    Supervisor 节点

    职责:
    1. 检查迭代次数，防止无限循环
    2. 验证状态转移合法性
    3. PENDING 状态自动转移到 PERCEIVING（启动工作流）
    4. 路由到下一个节点

    Args:
        state: 当前 Agent 状态

    Returns:
        更新后的状态
    """
    iteration_count = state.get("iteration_count", 0)

    # 检查是否超过最大迭代次数
    if iteration_count >= MAX_ITERATIONS:
        logger.warning(f"Task {state['task_id']} exceeded max iterations ({MAX_ITERATIONS})")
        return {
            **state,
            "current_state": TaskState.COMPLETED,
            "error": f"Exceeded max iterations ({MAX_ITERATIONS})"
        }

    # 验证当前状态是否合法
    if state["current_state"] not in TaskState.__members__.values():
        logger.error(f"Invalid state: {state['current_state']}")
        return {
            **state,
            "current_state": TaskState.COMPLETED,
            "error": f"Invalid state: {state['current_state']}"
        }

    # PENDING 状态自动转移到 PERCEIVING（启动工作流）
    if state["current_state"] == TaskState.PENDING:
        logger.info(f"Task {state['task_id']} starting workflow: PENDING -> PERCEIVING")
        return {
            **state,
            "current_state": TaskState.PERCEIVING,
            "iteration_count": iteration_count + 1
        }

    # 增加迭代计数
    return {
        **state,
        "iteration_count": iteration_count + 1
    }

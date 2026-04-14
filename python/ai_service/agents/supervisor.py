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

    # COMPLETED 状态直接结束
    if state["current_state"] == TaskState.COMPLETED:
        logger.info(f"Task {state['task_id']} completed")
        return state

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
    # 或者转移到 RISK_PERCEPTION（启动四级 Agent 流程）
    if state["current_state"] == TaskState.PENDING:
        # 检查上下文是否包含传感器数据，如果有则启动四级 Agent 流程
        context = state.get("context", {})
        sensor_data = context.get("sensor_data", {})

        if sensor_data:
            # 有传感器数据，启动四级 Agent 流程
            logger.info(f"Task {state['task_id']} 启动四级 Agent 流程：PENDING -> RISK_PERCEPTION")
            return {
                **state,
                "current_state": TaskState.RISK_PERCEPTION,
                "iteration_count": iteration_count + 1
            }
        else:
            # 无传感器数据，启动旧流程
            logger.info(f"Task {state['task_id']} 启动标准流程：PENDING -> PERCEIVING")
            return {
                **state,
                "current_state": TaskState.PERCEIVING,
                "iteration_count": iteration_count + 1
            }

    # COMPLETED 状态直接结束（防止重复执行）
    if state["current_state"] == TaskState.COMPLETED:
        logger.info(f"Task {state['task_id']} already completed")
        return state

    # 其他状态（PERCEIVING, DECIDING, EXECUTING, 或四级 Agent 状态）
    # 只增加迭代计数，状态由业务节点返回时设置
    # route_by_state 会根据当前状态路由到对应的业务节点
    logger.debug(f"Task {state['task_id']} 状态：{state['current_state']}, 迭代：{iteration_count + 1}")
    return {
        **state,
        "iteration_count": iteration_count + 1
    }

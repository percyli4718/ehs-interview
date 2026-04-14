"""
LangGraph 状态机定义
Multi-Agent 编排的核心状态管理

状态流转:
    PENDING -> PERCEIVING -> DECIDING -> EXECUTING -> COMPLETED -> CLOSED
                  ^              |
                  |______________|
"""
from enum import Enum
from typing import TypedDict, Annotated, Sequence, List, Dict, Any, Optional
import operator


class TaskState(str, Enum):
    """
    任务状态枚举

    定义了 Multi-Agent 系统中任务的生命周期状态：

    Attributes:
        PENDING: 等待处理 - 任务已创建但尚未开始处理
        PERCEIVING: 环境感知中 - Agent 正在收集/分析环境信息
        DECIDING: 决策制定中 - Agent 正在制定行动计划
        EXECUTING: 任务执行中 - Agent 正在执行具体操作
        COMPLETED: 任务已完成 - 任务执行成功，等待关闭
        CLOSED: 任务已关闭 - 任务已归档，生命周期结束

        # 四级 Agent 业务状态
        RISK_PERCEPTION: 风险感知 - 传感器数据分析、事故类型识别
        PLAN_RETRIEVAL: 预案检索 - 调用 GraphRAG 检索应急预案
        PATH_PLANNING: 路径规划 - 计算最优疏散/救援路径
        RESOURCE_DISPATCH: 资源调度 - 生成资源调度清单
    """

    PENDING = "pending"             # 等待处理
    PERCEIVING = "perceiving"       # 环境感知中
    DECIDING = "deciding"           # 决策制定中
    EXECUTING = "executing"         # 任务执行中
    COMPLETED = "completed"         # 任务已完成
    CLOSED = "closed"               # 任务已关闭（归档）

    # 四级 Agent 业务状态
    RISK_PERCEPTION = "risk_perception"       # 风险感知
    PLAN_RETRIEVAL = "plan_retrieval"         # 预案检索
    PATH_PLANNING = "path_planning"           # 路径规划
    RESOURCE_DISPATCH = "resource_dispatch"   # 资源调度


# 状态转移表（定义每个状态的合法下一状态）
# 支持回退机制：允许在感知/决策/执行阶段根据情况回退到前一阶段
# 四级 Agent 流程：RISK_PERCEPTION -> PLAN_RETRIEVAL -> PATH_PLANNING -> RESOURCE_DISPATCH -> COMPLETED
STATE_TRANSITIONS: Dict[TaskState, List[TaskState]] = {
    TaskState.PENDING: [TaskState.PERCEIVING, TaskState.RISK_PERCEPTION],
    TaskState.PERCEIVING: [TaskState.DECIDING, TaskState.PENDING],  # 可回退
    TaskState.DECIDING: [TaskState.EXECUTING, TaskState.PERCEIVING],  # 可回退重新感知
    TaskState.EXECUTING: [TaskState.COMPLETED, TaskState.DECIDING],  # 可回退重新决策
    TaskState.COMPLETED: [TaskState.CLOSED],
    TaskState.CLOSED: [],  # 终止状态

    # 四级 Agent 业务状态转移
    TaskState.RISK_PERCEPTION: [TaskState.PLAN_RETRIEVAL],
    TaskState.PLAN_RETRIEVAL: [TaskState.PATH_PLANNING],
    TaskState.PATH_PLANNING: [TaskState.RESOURCE_DISPATCH],
    TaskState.RESOURCE_DISPATCH: [TaskState.COMPLETED],
}


def validate_transition(from_state: TaskState, to_state: TaskState) -> bool:
    """
    验证状态转移是否合法

    基于 STATE_TRANSITIONS 表验证从 from_state 到 to_state 的转移是否被允许。
    这是一个纯函数，不会修改任何状态。

    Args:
        from_state: 当前状态
        to_state: 目标状态

    Returns:
        bool: True 如果转移合法，False 如果转移非法

    Examples:
        >>> validate_transition(TaskState.PENDING, TaskState.PERCEIVING)
        True
        >>> validate_transition(TaskState.PENDING, TaskState.DECIDING)
        False
        >>> validate_transition(TaskState.CLOSED, TaskState.PENDING)
        False
    """
    return to_state in STATE_TRANSITIONS[from_state]


class AgentState(TypedDict):
    """
    Agent 状态类型定义

    用于 LangGraph 工作流的状态传递，包含任务执行过程中的所有必要信息。

    Attributes:
        task_id: 任务唯一标识符
        current_state: 当前任务状态
        messages: 消息历史列表（累积追加）
        context: 上下文数据字典，存储任务执行过程中的临时数据
        iteration_count: 迭代计数器，用于防止无限循环
        error: 错误信息（如果发生错误）

    Example:
        >>> state: AgentState = {
        ...     "task_id": "task-001",
        ...     "current_state": TaskState.PENDING,
        ...     "messages": [],
        ...     "context": {},
        ...     "iteration_count": 0,
        ...     "error": None
        ... }
    """
    task_id: str
    current_state: TaskState
    messages: Annotated[Sequence[str], operator.add]  # 消息历史（累积）
    context: Dict[str, Any]
    iteration_count: int
    error: Optional[str]

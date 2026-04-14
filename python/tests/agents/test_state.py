"""
LangGraph 状态机测试用例
测试 TaskState 枚举、状态转移表和 AgentState 类型定义
"""
import pytest
from typing import get_type_hints
from ai_service.agents.state import TaskState, STATE_TRANSITIONS, validate_transition, AgentState


class TestTaskStateEnum:
    """TaskState 枚举测试"""

    def test_task_state_enum_values(self):
        """测试 TaskState 枚举值"""
        assert TaskState.PENDING.value == "pending"
        assert TaskState.PERCEIVING.value == "perceiving"
        assert TaskState.DECIDING.value == "deciding"
        assert TaskState.EXECUTING.value == "executing"
        assert TaskState.COMPLETED.value == "completed"
        assert TaskState.CLOSED.value == "closed"

    def test_task_state_is_str_enum(self):
        """测试 TaskState 继承自 str 和 Enum"""
        assert isinstance(TaskState.PENDING, str)
        assert isinstance(TaskState.PENDING, TaskState)

    def test_task_state_all_values_unique(self):
        """测试所有状态值唯一"""
        values = [state.value for state in TaskState]
        assert len(values) == len(set(values)), "状态值必须唯一"


class TestStateTransitions:
    """状态转移表测试"""

    def test_state_transitions_complete(self):
        """测试状态转移表覆盖所有状态"""
        for state in TaskState:
            assert state in STATE_TRANSITIONS, f"状态 {state} 缺少转移定义"

    def test_state_transitions_valid_types(self):
        """测试状态转移表中的值都是 TaskState 类型"""
        for from_state, to_states in STATE_TRANSITIONS.items():
            assert isinstance(from_state, TaskState), f"键 {from_state} 不是 TaskState 类型"
            assert isinstance(to_states, list), f"值 {to_states} 不是列表类型"
            for to_state in to_states:
                assert isinstance(to_state, TaskState), f"转移目标 {to_state} 不是 TaskState 类型"

    def test_pending_transitions(self):
        """测试 PENDING 状态转移"""
        # PENDING 只能转移到 PERCEIVING
        assert TaskState.PERCEIVING in STATE_TRANSITIONS[TaskState.PENDING]
        assert TaskState.DECIDING not in STATE_TRANSITIONS[TaskState.PENDING]
        assert TaskState.EXECUTING not in STATE_TRANSITIONS[TaskState.PENDING]

    def test_closed_is_terminal_state(self):
        """测试 CLOSED 是终止状态，没有出边"""
        assert len(STATE_TRANSITIONS[TaskState.CLOSED]) == 0

    def test_perceiving_transitions(self):
        """测试 PERCEIVING 状态转移（可回退）"""
        transitions = STATE_TRANSITIONS[TaskState.PERCEIVING]
        assert TaskState.DECIDING in transitions
        assert TaskState.PENDING in transitions  # 可回退


class TestValidateTransition:
    """状态转移验证函数测试"""

    def test_valid_transition_pending_to_perceiving(self):
        """测试合法转移：PENDING -> PERCEIVING"""
        assert validate_transition(TaskState.PENDING, TaskState.PERCEIVING) is True

    def test_valid_transition_perceiving_to_deciding(self):
        """测试合法转移：PERCEIVING -> DECIDING"""
        assert validate_transition(TaskState.PERCEIVING, TaskState.DECIDING) is True

    def test_valid_transition_deciding_to_executing(self):
        """测试合法转移：DECIDING -> EXECUTING"""
        assert validate_transition(TaskState.DECIDING, TaskState.EXECUTING) is True

    def test_valid_transition_executing_to_completed(self):
        """测试合法转移：EXECUTING -> COMPLETED"""
        assert validate_transition(TaskState.EXECUTING, TaskState.COMPLETED) is True

    def test_valid_transition_completed_to_closed(self):
        """测试合法转移：COMPLETED -> CLOSED"""
        assert validate_transition(TaskState.COMPLETED, TaskState.CLOSED) is True

    def test_invalid_transition_pending_to_deciding(self):
        """测试非法转移：PENDING -> DECIDING（跳过感知）"""
        assert validate_transition(TaskState.PENDING, TaskState.DECIDING) is False

    def test_invalid_transition_perceiving_to_executing(self):
        """测试非法转移：PERCEIVING -> EXECUTING（跳过决策）"""
        assert validate_transition(TaskState.PERCEIVING, TaskState.EXECUTING) is False

    def test_invalid_transition_from_closed(self):
        """测试非法转移：从 CLOSED 转移到任何状态"""
        for state in TaskState:
            if state != TaskState.CLOSED:
                assert validate_transition(TaskState.CLOSED, state) is False

    def test_invalid_transition_closed_to_pending(self):
        """测试非法转移：CLOSED -> PENDING（已关闭不能重启）"""
        assert validate_transition(TaskState.CLOSED, TaskState.PENDING) is False


class TestAgentStateTypedDict:
    """AgentState 类型定义测试"""

    def test_agent_state_type_hints(self):
        """测试 AgentState 类型注解"""
        hints = get_type_hints(AgentState)
        assert "task_id" in hints
        assert "current_state" in hints
        assert "messages" in hints
        assert "context" in hints
        assert "iteration_count" in hints
        assert "error" in hints

    def test_agent_state_instance(self):
        """测试 AgentState 实例创建"""
        state: AgentState = {
            "task_id": "test-1",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {},
            "iteration_count": 0,
            "error": None
        }
        assert state["task_id"] == "test-1"
        assert state["current_state"] == TaskState.PENDING
        assert state["messages"] == []
        assert state["context"] == {}
        assert state["iteration_count"] == 0
        assert state["error"] is None

    def test_agent_state_messages_is_list(self):
        """测试 messages 字段是列表类型"""
        state: AgentState = {
            "task_id": "test-2",
            "current_state": TaskState.PERCEIVING,
            "messages": ["msg1", "msg2"],
            "context": {"key": "value"},
            "iteration_count": 1,
            "error": None
        }
        assert isinstance(state["messages"], list)
        assert len(state["messages"]) == 2

    def test_agent_state_context_is_dict(self):
        """测试 context 字段是字典类型"""
        state: AgentState = {
            "task_id": "test-3",
            "current_state": TaskState.DECIDING,
            "messages": [],
            "context": {"data": {"nested": True}},
            "iteration_count": 0,
            "error": "some error"
        }
        assert isinstance(state["context"], dict)
        assert state["error"] == "some error"


class TestIterationCount:
    """迭代计数器测试"""

    def test_iteration_count_initialization(self):
        """测试 iteration_count 初始化"""
        state: AgentState = {
            "task_id": "test-4",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {},
            "iteration_count": 0,
            "error": None
        }
        assert state["iteration_count"] == 0

    def test_iteration_count_increment(self):
        """测试 iteration_count 递增"""
        state: AgentState = {
            "task_id": "test-5",
            "current_state": TaskState.EXECUTING,
            "messages": [],
            "context": {},
            "iteration_count": 5,
            "error": None
        }
        state["iteration_count"] += 1
        assert state["iteration_count"] == 6


class TestStateTransitionsBacktrack:
    """回退状态转移测试"""

    def test_deciding_can_backtrack_to_perceiving(self):
        """测试 DECIDING 可以回退到 PERCEIVING（重新感知）"""
        assert TaskState.PERCEIVING in STATE_TRANSITIONS[TaskState.DECIDING]
        assert validate_transition(TaskState.DECIDING, TaskState.PERCEIVING) is True

    def test_executing_can_backtrack_to_deciding(self):
        """测试 EXECUTING 可以回退到 DECIDING（重新决策）"""
        assert TaskState.DECIDING in STATE_TRANSITIONS[TaskState.EXECUTING]
        assert validate_transition(TaskState.EXECUTING, TaskState.DECIDING) is True

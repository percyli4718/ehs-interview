"""
LangGraph 工作流测试
测试 Supervisor + Agent 节点的状态路由和任务执行
"""
import pytest
from ai_service.agents.workflow import build_agent_workflow
from ai_service.agents.state import AgentState, TaskState


class TestWorkflowBasics:
    """基础工作流测试"""

    def test_workflow_builds_successfully(self):
        """测试 1: 工作流构建成功"""
        workflow = build_agent_workflow()
        assert workflow is not None

    def test_workflow_routes_from_pending(self):
        """测试 2: PENDING 状态路由"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-pending",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # PENDING 会启动完整工作流：PENDING -> PERCEIVING -> DECIDING -> EXECUTING -> COMPLETED
        assert result["current_state"] in [
            TaskState.PERCEIVING,
            TaskState.DECIDING,
            TaskState.EXECUTING,
            TaskState.COMPLETED
        ]

    def test_workflow_routes_from_perceiving(self):
        """测试 3: PERCEIVING 状态路由"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-perceiving",
            "current_state": TaskState.PERCEIVING,
            "messages": ["initial message"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # PERCEIVING 应该路由到 perception_agent，然后转移到 DECIDING
        assert result["current_state"] in [
            TaskState.DECIDING,
            TaskState.EXECUTING,
            TaskState.COMPLETED
        ]

    def test_workflow_routes_from_deciding(self):
        """测试 4: DECIDING 状态路由"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-deciding",
            "current_state": TaskState.DECIDING,
            "messages": ["initial message"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # DECIDING 应该路由到 decision_agent，然后转移到 EXECUTING
        assert result["current_state"] in [
            TaskState.EXECUTING,
            TaskState.COMPLETED
        ]

    def test_workflow_routes_from_executing(self):
        """测试 5: EXECUTING 状态路由"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-executing",
            "current_state": TaskState.EXECUTING,
            "messages": ["initial message"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # EXECUTING 应该路由到 execution_agent，然后转移到 COMPLETED
        assert result["current_state"] == TaskState.COMPLETED


class TestWorkflowCompletion:
    """工作流完成性测试"""

    def test_workflow_completes_task(self):
        """测试 6: 任务完成流程"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-complete",
            "current_state": TaskState.PENDING,
            "messages": ["初始消息"],
            "context": {"key": "value"},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        assert result["task_id"] == "test-complete"
        assert len(result["messages"]) >= 1  # 至少保留初始消息

    def test_workflow_completed_state_ends(self):
        """测试 7: COMPLETED 状态结束"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-completed",
            "current_state": TaskState.COMPLETED,
            "messages": ["task done"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # COMPLETED 状态应该直接结束，保持 COMPLETED
        assert result["current_state"] == TaskState.COMPLETED

    def test_workflow_closed_state_ends(self):
        """测试 8: CLOSED 状态结束"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-closed",
            "current_state": TaskState.CLOSED,
            "messages": ["archived"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # CLOSED 状态应该保持 CLOSED
        assert result["current_state"] == TaskState.CLOSED


class TestWorkflowEdgeCases:
    """边界情况测试"""

    def test_workflow_accumulates_messages(self):
        """测试 9: 消息累积"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-messages",
            "current_state": TaskState.EXECUTING,
            "messages": ["msg1", "msg2"],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # 消息应该累积，至少包含初始的 2 条 + execution 添加的 1 条
        assert len(result["messages"]) >= 2
        assert "msg1" in result["messages"]
        assert "msg2" in result["messages"]

    def test_workflow_increments_iteration_count(self):
        """测试 10: 迭代计数增加"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-iteration",
            "current_state": TaskState.EXECUTING,
            "messages": [],
            "context": {},
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)
        # 迭代计数应该增加
        assert result["iteration_count"] >= 1

    def test_workflow_max_iterations_exceeded(self):
        """测试 11: 超过最大迭代次数处理"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-max-iter",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {},
            "iteration_count": 100,  # 超过最大迭代次数
            "error": None
        }

        result = workflow.invoke(initial_state)
        # 应该检测到超过最大迭代次数并结束
        assert result["current_state"] == TaskState.COMPLETED
        assert "Exceeded max iterations" in result["error"]

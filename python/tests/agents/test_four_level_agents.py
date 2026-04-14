"""
四级 Agent 集成测试
测试风险感知 -> 预案检索 -> 路径规划 -> 资源调度完整流程
"""
import pytest
from ai_service.agents.workflow import build_agent_workflow, create_four_level_agent_workflow
from ai_service.agents.state import AgentState, TaskState


class TestFourLevelAgentWorkflow:
    """四级 Agent 工作流测试"""

    def test_workflow_builds_successfully(self):
        """测试 1: 工作流构建成功"""
        workflow = build_agent_workflow()
        assert workflow is not None

    def test_four_level_agent_complete_flow(self):
        """测试 2: 四级 Agent 完整流程"""
        workflow = create_four_level_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-fire-1",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 75,
                    "smoke": 0.8,
                    "severity": 3
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证流程完成
        assert result["current_state"] == TaskState.COMPLETED
        # 至少 4 条 Agent 消息（风险感知、预案检索、路径规划、资源调度）
        assert len(result["messages"]) >= 4
        # 验证资源调度结果
        assert "resources" in result["context"]

    def test_risk_perception_identifies_fire(self):
        """测试 3: 风险感知识别火灾"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-fire-type",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 80,
                    "smoke": 0.9,
                    "severity": 2
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证识别为火灾
        assert result["context"].get("incident_type") == "fire"
        # 验证事故等级
        assert result["context"].get("incident_level") in ["I", "II", "III", "IV"]

    def test_risk_perception_identifies_gas_leak(self):
        """测试 4: 风险感知识别气体泄漏"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-gas-leak",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 25,
                    "smoke": 0.1,
                    "gas": 0.5,
                    "severity": 2
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证识别为气体泄漏
        assert result["context"].get("incident_type") == "gas_leak"

    def test_risk_perception_identifies_chemical_spill(self):
        """测试 5: 风险感知识别化学品泄漏"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-chemical",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 25,
                    "smoke": 0.1,
                    "gas": 0.1,
                    "chemical": 0.6,
                    "severity": 2
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证识别为化学品泄漏
        assert result["context"].get("incident_type") == "chemical"

    def test_path_planning_generates_routes(self):
        """测试 6: 路径规划生成疏散和救援路径"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-path-planning",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 70,
                    "smoke": 0.7,
                    "severity": 3
                },
                "location": {"x": 100, "y": 200}
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证疏散路径
        assert "evacuation_route" in result["context"]
        evacuation_route = result["context"]["evacuation_route"]
        assert len(evacuation_route) >= 3  # 至少 3 个点

        # 验证救援路径
        assert "rescue_route" in result["context"]
        rescue_route = result["context"]["rescue_route"]
        assert len(rescue_route) >= 2  # 至少 2 个点

    def test_resource_dispatch_generates_list(self):
        """测试 7: 资源调度生成资源清单"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-resource-dispatch",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 85,
                    "smoke": 0.9,
                    "severity": 4  # I 级事故
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证资源清单
        resources = result["context"].get("resources", [])
        assert len(resources) >= 5  # I 级事故应该有很多资源

        # 验证资源类型
        resource_types = [r["type"] for r in resources]
        assert "vehicle" in resource_types
        assert "personnel" in resource_types

    def test_messages_accumulate(self):
        """测试 8: 消息累积"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-messages",
            "current_state": TaskState.PENDING,
            "messages": ["初始消息"],
            "context": {
                "sensor_data": {
                    "temperature": 65,
                    "smoke": 0.6,
                    "severity": 2
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证消息累积
        assert len(result["messages"]) >= 5  # 初始 1 条 + 4 个 Agent 各 1 条
        assert "初始消息" in result["messages"]

    def test_iteration_count_increments(self):
        """测试 9: 迭代计数增加"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-iteration",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 65,
                    "smoke": 0.6,
                    "severity": 1
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 迭代计数应该增加（4 个 Agent + supervisor）
        assert result["iteration_count"] >= 4

    def test_level_1_incident_resources(self):
        """测试 10: I 级事故资源配置"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-level-1",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 120,
                    "smoke": 1.0,
                    "severity": 5  # I 级
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        resources = result["context"].get("resources", [])
        # I 级事故资源应该更多
        assert len(resources) >= 8

        # 验证有救护车
        resource_names = [r["name"] for r in resources]
        assert "救护车" in resource_names

    def test_level_4_incident_resources(self):
        """测试 11: IV 级事故资源配置"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-level-4",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 55,
                    "smoke": 0.55,  # 刚刚超过火灾阈值
                    "severity": 1  # IV 级
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        resources = result["context"].get("resources", [])
        # IV 级火灾资源配置
        assert len(resources) >= 3
        # 验证是火灾资源
        assert result["context"].get("incident_type") == "fire"


class TestFourLevelAgentStateTransitions:
    """四级 Agent 状态转移测试"""

    def test_risk_perception_to_plan_retrieval(self):
        """测试状态转移：RISK_PERCEPTION -> PLAN_RETRIEVAL"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-transition-1",
            "current_state": TaskState.RISK_PERCEPTION,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 70,
                    "smoke": 0.7,
                    "severity": 2
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 风险感知后应该进入预案检索或后续状态
        assert result["current_state"] in [
            TaskState.PLAN_RETRIEVAL,
            TaskState.PATH_PLANNING,
            TaskState.RESOURCE_DISPATCH,
            TaskState.COMPLETED
        ]

    def test_plan_retrieval_to_path_planning(self):
        """测试状态转移：PLAN_RETRIEVAL -> PATH_PLANNING"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-transition-2",
            "current_state": TaskState.PLAN_RETRIEVAL,
            "messages": [],
            "context": {
                "incident_type": "fire",
                "incident_level": "II"
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 预案检索后应该进入路径规划或后续状态
        assert result["current_state"] in [
            TaskState.PATH_PLANNING,
            TaskState.RESOURCE_DISPATCH,
            TaskState.COMPLETED
        ]

    def test_path_planning_to_resource_dispatch(self):
        """测试状态转移：PATH_PLANNING -> RESOURCE_DISPATCH"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-transition-3",
            "current_state": TaskState.PATH_PLANNING,
            "messages": [],
            "context": {
                "incident_type": "fire",
                "incident_level": "II",
                "location": {"x": 50, "y": 100}
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 路径规划后应该进入资源调度或完成
        assert result["current_state"] in [
            TaskState.RESOURCE_DISPATCH,
            TaskState.COMPLETED
        ]

    def test_resource_dispatch_to_completed(self):
        """测试状态转移：RESOURCE_DISPATCH -> COMPLETED"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-transition-4",
            "current_state": TaskState.RESOURCE_DISPATCH,
            "messages": [],
            "context": {
                "incident_type": "fire",
                "incident_level": "II"
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 资源调度后应该完成
        assert result["current_state"] == TaskState.COMPLETED


class TestFourLevelAgentWithContext:
    """四级 Agent 上下文字验测试"""

    def test_context_preserves_sensor_data(self):
        """测试上下文保留传感器数据"""
        workflow = build_agent_workflow()

        sensor_data = {
            "temperature": 75,
            "smoke": 0.8,
            "gas": 0.2,
            "severity": 3,
            "device_id": "sensor-001",
            "timestamp": "2026-04-14T10:00:00Z"
        }

        initial_state: AgentState = {
            "task_id": "test-context",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": sensor_data
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证传感器数据保留
        assert result["context"].get("sensor_data") == sensor_data

    def test_context_contains_all_agent_outputs(self):
        """测试上下文包含所有 Agent 输出"""
        workflow = build_agent_workflow()

        initial_state: AgentState = {
            "task_id": "test-context-all",
            "current_state": TaskState.PENDING,
            "messages": [],
            "context": {
                "sensor_data": {
                    "temperature": 75,
                    "smoke": 0.8,
                    "severity": 3
                }
            },
            "iteration_count": 0,
            "error": None
        }

        result = workflow.invoke(initial_state)

        # 验证包含所有 Agent 的输出
        context = result["context"]
        assert "incident_type" in context  # 风险感知输出
        assert "incident_level" in context  # 风险感知输出
        assert "evacuation_route" in context  # 路径规划输出
        assert "rescue_route" in context  # 路径规划输出
        assert "resources" in context  # 资源调度输出

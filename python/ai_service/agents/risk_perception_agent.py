"""
风险感知 Agent
传感器数据分析、事故类型识别、事故等级评估
"""
import logging
from typing import Dict, Any, Optional
from enum import Enum
from .state import AgentState, TaskState

logger = logging.getLogger(__name__)


class IncidentType(str, Enum):
    """事故类型定义"""
    FIRE = "fire"                    # 火灾
    GAS_LEAK = "gas_leak"           # 气体泄漏
    EQUIPMENT_FAILURE = "equipment"  # 设备故障
    CHEMICAL_SPILL = "chemical"      # 化学品泄漏
    POWER_OUTAGE = "power"           # 电力故障
    WATER_LEAK = "water"            # 水泄漏


class IncidentLevel(str, Enum):
    """事故等级定义"""
    LEVEL_1 = "I"    # 特别重大
    LEVEL_2 = "II"   # 重大
    LEVEL_3 = "III"  # 较大
    LEVEL_4 = "IV"   # 一般


def risk_perception_node(state: AgentState) -> AgentState:
    """
    风险感知节点

    职责:
    1. 分析传感器数据（温度、烟雾、气体浓度等）
    2. 识别事故类型
    3. 评估事故等级
    4. 确定影响范围

    输入：传感器数据（temperature, smoke, gas, severity 等）
    输出：事故类型、事故等级、影响范围

    Returns:
        更新后的 Agent 状态（流转到预案检索状态）
    """
    context = state.get("context", {})
    sensor_data = context.get("sensor_data", {})

    # 如果上下文中已有明确指定的 incident_type（用户输入），优先使用
    existing_type = context.get("incident_type", "")
    existing_level = context.get("incident_level", "")

    if existing_type and existing_type not in ("fire", "gas_leak", "equipment", "chemical", "power", "water"):
        # 用户指定的中文类型（如"电气火灾"），保留不变
        incident_type_value = existing_type
    else:
        # 基于传感器数据识别事故类型
        incident_type = _identify_incident_type(sensor_data)
        incident_type_value = incident_type.value

    # 事故等级评估（如果用户已指定等级，优先使用用户输入）
    if existing_level:
        incident_level_value = existing_level
    else:
        incident_level = _assess_incident_level(sensor_data, incident_type if not existing_type else None)
        incident_level_value = incident_level.value

    # 影响范围估算（基于事故等级）
    affected_area = _estimate_affected_area(incident_level_value)

    logger.info(f"[{state['task_id']}] 风险感知完成：类型={incident_type_value}, 等级={incident_level_value}, 影响范围={affected_area}")

    return {
        **state,
        "current_state": TaskState.PLAN_RETRIEVAL,  # 流转到预案检索
        "messages": [
            *state["messages"],
            f"风险感知：{incident_type_value} ({incident_level_value}) - 影响范围：{affected_area}"
        ],
        "context": {
            **context,
            "incident_type": incident_type_value,
            "incident_level": incident_level_value,
            "affected_area": affected_area,
            "sensor_data": sensor_data,
        }
    }


def _identify_incident_type(sensor_data: Dict[str, Any]) -> IncidentType:
    """
    识别事故类型

    基于传感器数据的规则引擎：
    - 烟雾 > 0.5 或 温度 > 60°C -> 火灾
    - 气体浓度 > 0.3 -> 气体泄漏
    - 电压异常 -> 电力故障
    - 水浸传感器触发 -> 水泄漏
    - 化学品浓度超标 -> 化学品泄漏
    - 其他 -> 设备故障

    Args:
        sensor_data: 传感器数据字典

    Returns:
        IncidentType: 识别的事故类型
    """
    temperature = sensor_data.get("temperature", 25)
    smoke = sensor_data.get("smoke", 0)
    gas = sensor_data.get("gas", 0)
    voltage = sensor_data.get("voltage", 220)
    water = sensor_data.get("water", 0)
    chemical = sensor_data.get("chemical", 0)

    # 火灾检测
    if smoke > 0.5 or temperature > 60:
        logger.debug(f"检测到火灾：smoke={smoke}, temperature={temperature}")
        return IncidentType.FIRE

    # 气体泄漏检测
    if gas > 0.3:
        logger.debug(f"检测到气体泄漏：gas={gas}")
        return IncidentType.GAS_LEAK

    # 化学品泄漏检测
    if chemical > 0.4:
        logger.debug(f"检测到化学品泄漏：chemical={chemical}")
        return IncidentType.CHEMICAL_SPILL

    # 水泄漏检测
    if water > 0.5:
        logger.debug(f"检测到水泄漏：water={water}")
        return IncidentType.WATER_LEAK

    # 电力故障检测
    if voltage < 180 or voltage > 250:
        logger.debug(f"检测到电力故障：voltage={voltage}")
        return IncidentType.POWER_OUTAGE

    # 默认：设备故障
    logger.debug("未检测到明显异常，归类为设备故障")
    return IncidentType.EQUIPMENT_FAILURE


def _assess_incident_level(sensor_data: Dict[str, Any], incident_type: Optional[IncidentType] = None) -> IncidentLevel:
    """
    评估事故等级

    基于严重程度和事故类型的综合评估：
    - severity >= 4 或 温度 > 100°C -> I 级（特别重大）
    - severity >= 3 或 温度 > 80°C -> II 级（重大）
    - severity >= 2 或 温度 > 60°C -> III 级（较大）
    - 其他 -> IV 级（一般）

    Args:
        sensor_data: 传感器数据字典
        incident_type: 事故类型

    Returns:
        IncidentLevel: 评估的事故等级
    """
    severity = sensor_data.get("severity", 1)
    temperature = sensor_data.get("temperature", 25)

    # I 级（特别重大）
    if severity >= 4 or temperature > 100:
        return IncidentLevel.LEVEL_1

    # II 级（重大）
    if severity >= 3 or temperature > 80:
        return IncidentLevel.LEVEL_2

    # III 级（较大）
    if severity >= 2 or temperature > 60:
        return IncidentLevel.LEVEL_3

    # IV 级（一般）
    return IncidentLevel.LEVEL_4


def _estimate_affected_area(incident_level: IncidentLevel) -> Dict[str, Any]:
    """
    估算影响范围

    Args:
        incident_level: 事故等级

    Returns:
        影响范围字典（radius_meters, zone_type）
    """
    area_config = {
        IncidentLevel.LEVEL_1: {"radius_meters": 500, "zone_type": "full_evacuation"},
        IncidentLevel.LEVEL_2: {"radius_meters": 200, "zone_type": "partial_evacuation"},
        IncidentLevel.LEVEL_3: {"radius_meters": 50, "zone_type": "caution_zone"},
        IncidentLevel.LEVEL_4: {"radius_meters": 10, "zone_type": "monitoring"},
    }
    return area_config.get(incident_level, {"radius_meters": 10, "zone_type": "unknown"})

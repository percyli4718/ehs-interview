"""
资源调度 Agent
生成资源调度清单（车辆、人员、物资）
"""
import logging
from typing import List, Dict, Any
from .state import AgentState, TaskState

logger = logging.getLogger(__name__)


def resource_dispatch_node(state: AgentState) -> AgentState:
    """
    资源调度节点

    职责:
    1. 基于事故类型和等级生成资源清单
    2. 调度车辆、人员、物资
    3. 通知相关部门

    输入：事故类型、事故等级、预案
    输出：资源调度清单

    Args:
        state: 当前 Agent 状态

    Returns:
        更新后的 Agent 状态（完成状态）
    """
    context = state.get("context", {})
    incident_type = context.get("incident_type", "fire")
    incident_level = context.get("incident_level", "IV")
    retrieved_plans = context.get("retrieved_plans", [])

    logger.info(f"[{state['task_id']}] 开始资源调度：类型={incident_type}, 等级={incident_level}")

    # 生成资源清单
    resources = _generate_resource_list(incident_type, incident_level)

    # 生成通知列表
    notifications = _generate_notifications(incident_type, incident_level)

    logger.info(f"[{state['task_id']}] 资源调度完成：{len(resources)} 项资源")

    return {
        **state,
        "current_state": TaskState.COMPLETED,  # 完成
        "messages": [
            *state["messages"],
            f"资源调度：已生成 {len(resources)} 项资源清单，通知 {len(notifications)} 个部门"
        ],
        "context": {
            **context,
            "resources": resources,  # 已经是字典列表
            "notifications": notifications,
            "dispatch_summary": _generate_dispatch_summary(resources),
        }
    }


def _generate_resource_list(incident_type: str, incident_level: str) -> List[Dict[str, Any]]:
    """
    生成资源清单

    基于事故类型和等级的资源配置规则：
    - I 级：最大规模响应
    - II 级：大规模响应
    - III 级：中等规模响应
    - IV 级：基本响应

    Args:
        incident_type: 事故类型（支持英文码和中文名称）
        incident_level: 事故等级

    Returns:
        资源列表
    """
    # 中文事故类型到英文码的映射
    type_mapping = {
        "火灾": "fire",
        "电气火灾": "fire",
        "气体泄漏": "gas_leak",
        "化学品泄漏": "chemical",
        "危化品泄漏": "chemical",
        "设备故障": "equipment",
        "电力故障": "power",
        "水泄漏": "water",
        "洪涝灾害": "water",
        "有限空间中毒": "gas_leak",
        "高处坠落": "equipment",
        "特种设备事故": "equipment",
    }

    # 归一化为英文码
    canonical_type = type_mapping.get(incident_type, incident_type)

    resources = []

    # 火灾资源配置
    if canonical_type == "fire":
        resources = _get_fire_resources(incident_level)

    # 气体泄漏资源配置
    elif canonical_type == "gas_leak":
        resources = _get_gas_leak_resources(incident_level)

    # 化学品泄漏资源配置
    elif canonical_type == "chemical":
        resources = _get_chemical_resources(incident_level)

    # 设备故障资源配置
    elif canonical_type == "equipment":
        resources = _get_equipment_resources(incident_level)

    # 电力故障资源配置
    elif canonical_type == "power":
        resources = _get_power_resources(incident_level)

    # 水泄漏资源配置
    elif canonical_type == "water":
        resources = _get_water_resources(incident_level)

    # 默认资源配置
    else:
        resources = _get_default_resources(incident_level)

    return resources


def _get_fire_resources(level: str) -> List[Dict[str, Any]]:
    """火灾资源配置"""
    if level in ["I", "II"]:
        return [
            {"type": "vehicle", "name": "泡沫消防车", "count": 4, "unit": "辆", "status": "dispatched"},
            {"type": "vehicle", "name": "云梯车", "count": 2, "unit": "辆", "status": "dispatched"},
            {"type": "vehicle", "name": "指挥车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 20, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "指挥官", "count": 2, "unit": "人", "status": "dispatched"},
            {"type": "medical", "name": "救护车", "count": 3, "unit": "辆", "status": "dispatched"},
            {"type": "medical", "name": "医护人员", "count": 6, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "空气呼吸器", "count": 30, "unit": "套", "status": "dispatched"},
            {"type": "material", "name": "消防水带", "count": 20, "unit": "条", "status": "dispatched"},
            {"type": "communication", "name": "对讲机", "count": 25, "unit": "部", "status": "dispatched"},
        ]
    elif level == "III":
        return [
            {"type": "vehicle", "name": "泡沫消防车", "count": 2, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 10, "unit": "人", "status": "dispatched"},
            {"type": "medical", "name": "救护车", "count": 1, "unit": "辆", "status": "standby"},
            {"type": "equipment", "name": "空气呼吸器", "count": 15, "unit": "套", "status": "dispatched"},
            {"type": "communication", "name": "对讲机", "count": 12, "unit": "部", "status": "dispatched"},
        ]
    else:  # LEVEL_IV
        return [
            {"type": "vehicle", "name": "泡沫消防车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 5, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "空气呼吸器", "count": 8, "unit": "套", "status": "dispatched"},
            {"type": "communication", "name": "对讲机", "count": 6, "unit": "部", "status": "dispatched"},
        ]


def _get_gas_leak_resources(level: str) -> List[Dict[str, Any]]:
    """气体泄漏资源配置"""
    if level in ["I", "II"]:
        return [
            {"type": "vehicle", "name": "气体检测车", "count": 2, "unit": "辆", "status": "dispatched"},
            {"type": "vehicle", "name": "消防车", "count": 3, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "气体处置专家", "count": 5, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 15, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "气体检测仪", "count": 10, "unit": "台", "status": "dispatched"},
            {"type": "equipment", "name": "防毒面具", "count": 30, "unit": "套", "status": "dispatched"},
            {"type": "medical", "name": "救护车", "count": 2, "unit": "辆", "status": "dispatched"},
        ]
    elif level == "III":
        return [
            {"type": "vehicle", "name": "气体检测车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "vehicle", "name": "消防车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "气体处置专家", "count": 2, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 8, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "气体检测仪", "count": 5, "unit": "台", "status": "dispatched"},
        ]
    else:
        return [
            {"type": "vehicle", "name": "气体检测车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "气体处置专家", "count": 1, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 3, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "气体检测仪", "count": 2, "unit": "台", "status": "dispatched"},
        ]


def _get_chemical_resources(level: str) -> List[Dict[str, Any]]:
    """化学品泄漏资源配置"""
    if level in ["I", "II"]:
        return [
            {"type": "vehicle", "name": "化学品处置车", "count": 2, "unit": "辆", "status": "dispatched"},
            {"type": "vehicle", "name": "消防车", "count": 3, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "化学品处置专家", "count": 5, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 15, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "防化服", "count": 20, "unit": "套", "status": "dispatched"},
            {"type": "equipment", "name": "吸附材料", "count": 50, "unit": "kg", "status": "dispatched"},
            {"type": "medical", "name": "救护车", "count": 3, "unit": "辆", "status": "dispatched"},
        ]
    elif level == "III":
        return [
            {"type": "vehicle", "name": "化学品处置车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "化学品处置专家", "count": 2, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 8, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "防化服", "count": 10, "unit": "套", "status": "dispatched"},
        ]
    else:
        return [
            {"type": "vehicle", "name": "化学品处置车", "count": 1, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "化学品处置专家", "count": 1, "unit": "人", "status": "dispatched"},
            {"type": "personnel", "name": "消防员", "count": 3, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "防化服", "count": 5, "unit": "套", "status": "dispatched"},
        ]


def _get_equipment_resources(level: str) -> List[Dict[str, Any]]:
    """设备故障资源配置"""
    base_resources = [
        {"type": "personnel", "name": "维修工程师", "count": 2, "unit": "人", "status": "dispatched"},
        {"type": "equipment", "name": "维修工具箱", "count": 2, "unit": "套", "status": "dispatched"},
    ]
    if level in ["I", "II"]:
        base_resources.extend([
            {"type": "personnel", "name": "设备专家", "count": 3, "unit": "人", "status": "dispatched"},
            {"type": "vehicle", "name": "工程车", "count": 2, "unit": "辆", "status": "dispatched"},
        ])
    return base_resources


def _get_power_resources(level: str) -> List[Dict[str, Any]]:
    """电力故障资源配置"""
    base_resources = [
        {"type": "personnel", "name": "电力工程师", "count": 2, "unit": "人", "status": "dispatched"},
        {"type": "equipment", "name": "电力检测仪器", "count": 2, "unit": "套", "status": "dispatched"},
        {"type": "vehicle", "name": "电力抢修车", "count": 1, "unit": "辆", "status": "dispatched"},
    ]
    if level in ["I", "II"]:
        base_resources.extend([
            {"type": "personnel", "name": "电力专家", "count": 3, "unit": "人", "status": "dispatched"},
            {"type": "vehicle", "name": "发电车", "count": 2, "unit": "辆", "status": "dispatched"},
        ])
    return base_resources


def _get_water_resources(level: str) -> List[Dict[str, Any]]:
    """水泄漏资源配置"""
    base_resources = [
        {"type": "personnel", "name": "水务工程师", "count": 2, "unit": "人", "status": "dispatched"},
        {"type": "equipment", "name": "抽水泵", "count": 2, "unit": "台", "status": "dispatched"},
        {"type": "vehicle", "name": "抢修车", "count": 1, "unit": "辆", "status": "dispatched"},
    ]
    if level in ["I", "II"]:
        base_resources.extend([
            {"type": "personnel", "name": "水务专家", "count": 2, "unit": "人", "status": "dispatched"},
            {"type": "equipment", "name": "抽水泵", "count": 5, "unit": "台", "status": "dispatched"},
            {"type": "material", "name": "沙袋", "count": 100, "unit": "个", "status": "dispatched"},
        ])
    return base_resources


def _get_default_resources(level: str) -> List[Dict[str, Any]]:
    """默认资源配置"""
    resources = [
        {"type": "personnel", "name": "应急人员", "count": 2, "unit": "人", "status": "dispatched"},
        {"type": "communication", "name": "对讲机", "count": 3, "unit": "部", "status": "dispatched"},
    ]
    if level in ["I", "II"]:
        resources.extend([
            {"type": "vehicle", "name": "应急车", "count": 2, "unit": "辆", "status": "dispatched"},
            {"type": "personnel", "name": "应急专家", "count": 3, "unit": "人", "status": "dispatched"},
        ])
    return resources


def _generate_notifications(incident_type: str, incident_level: str) -> List[Dict[str, str]]:
    """
    生成通知列表

    Args:
        incident_type: 事故类型
        incident_level: 事故等级

    Returns:
        通知列表
    """
    notifications = [
        {"department": "安全管理部门", "method": "短信 + 电话", "priority": "high"},
        {"department": "物业管理部门", "method": "短信", "priority": "medium"},
    ]

    if incident_level in ["I", "II"]:
        notifications.extend([
            {"department": "消防部门", "method": "电话", "priority": "urgent"},
            {"department": "医疗急救", "method": "电话", "priority": "urgent"},
            {"department": "园区管委会", "method": "短信 + 电话", "priority": "high"},
            {"department": "企业负责人", "method": "电话", "priority": "high"},
        ])

    # 归一化为英文码（用于通知判断）
    type_mapping_for_notification = {
        "火灾": "fire",
        "电气火灾": "fire",
        "气体泄漏": "gas_leak",
        "有限空间中毒": "gas_leak",
        "化学品泄漏": "chemical",
        "危化品泄漏": "chemical",
        "设备故障": "equipment",
        "高处坠落": "equipment",
        "特种设备事故": "equipment",
        "电力故障": "power",
        "水泄漏": "water",
        "洪涝灾害": "water",
    }
    canonical_type = type_mapping_for_notification.get(incident_type, incident_type)

    if canonical_type == "chemical":
        notifications.append(
            {"department": "环保局", "method": "电话", "priority": "high"}
        )

    return notifications


def _generate_dispatch_summary(resources: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    生成调度摘要

    Args:
        resources: 资源列表

    Returns:
        调度摘要
    """
    summary = {
        "total_items": len(resources),
        "by_type": {},
        "total_personnel": 0,
        "total_vehicles": 0,
    }

    for r in resources:
        rtype = r["type"]
        summary["by_type"][rtype] = summary["by_type"].get(rtype, 0) + r["count"]

        if rtype == "personnel":
            summary["total_personnel"] += r["count"]
        elif rtype == "vehicle":
            summary["total_vehicles"] += r["count"]

    return summary

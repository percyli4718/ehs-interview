"""
路径规划 Agent
计算最优疏散路径和救援路径
"""
import logging
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from enum import Enum
from .state import AgentState, TaskState

logger = logging.getLogger(__name__)


class RoutePointType(str, Enum):
    """路径点类型"""
    START = "start"           # 起点
    CORRIDOR = "corridor"     # 通道
    EXIT = "exit"             # 出口
    ASSEMBLY = "assembly"     # 集合点
    ENTRANCE = "entrance"     # 入口
    TARGET = "target"         # 目标点
    CHECKPOINT = "checkpoint" # 检查点


@dataclass
class RoutePoint:
    """路径点"""
    id: int
    name: str
    type: RoutePointType
    x: float
    y: float
    is_safe: bool = True  # 是否安全点


def path_planning_node(state: AgentState) -> AgentState:
    """
    路径规划节点

    职责:
    1. 基于事故位置和影响范围计算疏散路径
    2. 计算救援路径（消防/医疗）
    3. 避开危险区域

    输入：事故位置、影响范围
    输出：疏散路径、救援路径

    Args:
        state: 当前 Agent 状态

    Returns:
        更新后的 Agent 状态（流转到资源调度状态）
    """
    context = state.get("context", {})
    incident_location = context.get("location", {"x": 0, "y": 0})
    incident_level = context.get("incident_level", "IV")
    affected_area = context.get("affected_area", {})
    incident_type = context.get("incident_type", "fire")

    logger.info(f"[{state['task_id']}] 开始路径规划：location=({incident_location.get('x', 0)}, {incident_location.get('y', 0)})")

    # 计算疏散路径
    evacuation_route = _calculate_evacuation_route(
        incident_location,
        incident_level,
        affected_area,
        incident_type
    )

    # 计算救援路径
    rescue_route = _calculate_rescue_route(
        incident_location,
        incident_level,
        incident_type
    )

    # 计算安全集合点
    assembly_points = _find_assembly_points(incident_location, affected_area, incident_type)

    logger.info(f"[{state['task_id']}] 路径规划完成：疏散路径={len(evacuation_route)} 个点，救援路径={len(rescue_route)} 个点")

    return {
        **state,
        "current_state": TaskState.RESOURCE_DISPATCH,  # 流转到资源调度
        "messages": [
            *state["messages"],
            f"路径规划：已计算 {len(evacuation_route)} 个疏散点，{len(rescue_route)} 个救援点"
        ],
        "context": {
            **context,
            "evacuation_route": [
                {"id": p.id, "name": p.name, "type": p.type.value, "x": p.x, "y": p.y, "is_safe": p.is_safe}
                for p in evacuation_route
            ],
            "rescue_route": [
                {"id": p.id, "name": p.name, "type": p.type.value, "x": p.x, "y": p.y, "is_safe": p.is_safe}
                for p in rescue_route
            ],
            "assembly_points": assembly_points,
        }
    }


def _calculate_evacuation_route(
    incident_location: Dict[str, float],
    incident_level: str,
    affected_area: Dict[str, Any],
    incident_type: str = "fire"
) -> List[RoutePoint]:
    """
    计算疏散路径

    基于事故类型、位置和等级，计算从危险区域到安全集合点的疏散路径。
    不同事故类型使用不同的疏散路径点和检查点。

    Args:
        incident_location: 事故位置 {"x", "y"}
        incident_level: 事故等级
        affected_area: 影响范围 {"radius_meters", "zone_type"}
        incident_type: 事故类型（支持中文名称和英文码）

    Returns:
        疏散路径点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)
    radius = affected_area.get("radius_meters", 50)

    # 根据事故类型选择路径点配置
    waypoint_config = _get_evacuation_waypoints(incident_type)

    route = [
        RoutePoint(
            id=1,
            name=waypoint_config["start"],
            type=RoutePointType.START,
            x=x,
            y=y,
            is_safe=False
        ),
        RoutePoint(
            id=2,
            name=waypoint_config["corridor"],
            type=RoutePointType.CORRIDOR,
            x=x + radius * 0.3,
            y=y,
            is_safe=True
        ),
        RoutePoint(
            id=3,
            name=waypoint_config["checkpoint"],
            type=RoutePointType.CHECKPOINT,
            x=x + radius * 0.5,
            y=y + radius * 0.2,
            is_safe=True
        ),
        RoutePoint(
            id=4,
            name=waypoint_config["exit"],
            type=RoutePointType.EXIT,
            x=x + radius * 0.8,
            y=y,
            is_safe=True
        ),
        RoutePoint(
            id=5,
            name=waypoint_config["assembly"],
            type=RoutePointType.ASSEMBLY,
            x=x + radius * 1.5,
            y=y,
            is_safe=True
        ),
    ]

    return route


def _get_evacuation_waypoints(incident_type: str) -> Dict[str, str]:
    """根据事故类型获取疏散路径点名称配置"""
    configs = {
        # 火灾类
        "fire": {
            "start": "事故点（起点）",
            "corridor": "安全通道 A",
            "checkpoint": "防火检查点",
            "exit": "紧急出口 1",
            "assembly": "安全集合点",
        },
        "电气火灾": {
            "start": "电气事故点（起点）",
            "corridor": "断电安全通道",
            "checkpoint": "电气隔离检查点",
            "exit": "紧急出口 1",
            "assembly": "安全集合点",
        },
        # 泄漏类
        "gas_leak": {
            "start": "泄漏事故点（起点）",
            "corridor": "上风向安全通道",
            "checkpoint": "气体检测点",
            "exit": "上风紧急出口",
            "assembly": "上风向集合点",
        },
        "气体泄漏": {
            "start": "气体泄漏点（起点）",
            "corridor": "上风向安全通道",
            "checkpoint": "气体检测点",
            "exit": "上风紧急出口",
            "assembly": "上风向集合点",
        },
        "chemical": {
            "start": "化学品泄漏点（起点）",
            "corridor": "隔离安全通道",
            "checkpoint": "洗消点",
            "exit": "隔离区出口",
            "assembly": "洗消集合点",
        },
        "化学品泄漏": {
            "start": "化学品泄漏点（起点）",
            "corridor": "隔离安全通道",
            "checkpoint": "洗消点",
            "exit": "隔离区出口",
            "assembly": "洗消集合点",
        },
        "危化品泄漏": {
            "start": "危化品泄漏点（起点）",
            "corridor": "隔离安全通道",
            "checkpoint": "洗消点",
            "exit": "隔离区出口",
            "assembly": "洗消集合点",
        },
        # 其他类
        "equipment": {
            "start": "设备故障点（起点）",
            "corridor": "维修安全通道",
            "checkpoint": "设备隔离检查点",
            "exit": "安全出口",
            "assembly": "安全集合点",
        },
        "设备故障": {
            "start": "设备故障点（起点）",
            "corridor": "维修安全通道",
            "checkpoint": "设备隔离检查点",
            "exit": "安全出口",
            "assembly": "安全集合点",
        },
        "power": {
            "start": "电力故障点（起点）",
            "corridor": "断电安全通道",
            "checkpoint": "电力隔离检查点",
            "exit": "应急出口",
            "assembly": "应急集合点",
        },
        "电力故障": {
            "start": "电力故障点（起点）",
            "corridor": "断电安全通道",
            "checkpoint": "电力隔离检查点",
            "exit": "应急出口",
            "assembly": "应急集合点",
        },
        "water": {
            "start": "水患事故点（起点）",
            "corridor": "高处安全通道",
            "checkpoint": "水位监测点",
            "exit": "高处紧急出口",
            "assembly": "高地集合点",
        },
        "水泄漏": {
            "start": "水患事故点（起点）",
            "corridor": "高处安全通道",
            "checkpoint": "水位监测点",
            "exit": "高处紧急出口",
            "assembly": "高地集合点",
        },
        "洪涝灾害": {
            "start": "洪涝事故点（起点）",
            "corridor": "高处安全通道",
            "checkpoint": "水位监测点",
            "exit": "高处紧急出口",
            "assembly": "高地集合点",
        },
    }

    return configs.get(incident_type, configs["fire"])


def _calculate_rescue_route(
    incident_location: Dict[str, float],
    incident_level: str,
    incident_type: str = "fire"
) -> List[RoutePoint]:
    """
    计算救援路径

    计算从救援力量部署点到事故现场的救援路径。
    不同事故类型使用不同的救援起点和路径点。

    Args:
        incident_location: 事故位置 {"x", "y"}
        incident_level: 事故等级
        incident_type: 事故类型

    Returns:
        救援路径点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)

    # 根据事故类型选择救援路径配置
    rescue_config = _get_rescue_waypoints(incident_type)

    route = [
        RoutePoint(
            id=1,
            name=rescue_config["start"],
            type=RoutePointType.START,
            x=0,
            y=0,
            is_safe=True
        ),
        RoutePoint(
            id=2,
            name=rescue_config["entrance"],
            type=RoutePointType.ENTRANCE,
            x=x * 0.3,
            y=y * 0.3,
            is_safe=True
        ),
        RoutePoint(
            id=3,
            name=rescue_config["building_entrance"],
            type=RoutePointType.ENTRANCE,
            x=x * 0.7,
            y=y * 0.7,
            is_safe=True
        ),
        RoutePoint(
            id=4,
            name=rescue_config["target"],
            type=RoutePointType.TARGET,
            x=x,
            y=y,
            is_safe=False
        ),
    ]

    return route


def _get_rescue_waypoints(incident_type: str) -> Dict[str, str]:
    """根据事故类型获取救援路径点名称配置"""
    configs = {
        "fire": {
            "start": "消防站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "建筑入口",
            "target": "事故点（目标）",
        },
        "电气火灾": {
            "start": "电力抢修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "配电室入口",
            "target": "电气事故点（目标）",
        },
        "gas_leak": {
            "start": "气体处置站（起点）",
            "entrance": "上风向入口",
            "building_entrance": "隔离区入口",
            "target": "泄漏点（目标）",
        },
        "气体泄漏": {
            "start": "气体处置站（起点）",
            "entrance": "上风向入口",
            "building_entrance": "隔离区入口",
            "target": "泄漏点（目标）",
        },
        "chemical": {
            "start": "化学品处置站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "洗消入口",
            "target": "化学品泄漏点（目标）",
        },
        "化学品泄漏": {
            "start": "化学品处置站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "洗消入口",
            "target": "化学品泄漏点（目标）",
        },
        "危化品泄漏": {
            "start": "危化品处置站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "洗消入口",
            "target": "危化品泄漏点（目标）",
        },
        "equipment": {
            "start": "维修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "设备区入口",
            "target": "设备故障点（目标）",
        },
        "设备故障": {
            "start": "维修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "设备区入口",
            "target": "设备故障点（目标）",
        },
        "power": {
            "start": "电力抢修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "配电室入口",
            "target": "电力故障点（目标）",
        },
        "电力故障": {
            "start": "电力抢修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "配电室入口",
            "target": "电力故障点（目标）",
        },
        "water": {
            "start": "水务抢修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "泵房入口",
            "target": "水患事故点（目标）",
        },
        "水泄漏": {
            "start": "水务抢修站（起点）",
            "entrance": "园区主入口",
            "building_entrance": "泵房入口",
            "target": "水患事故点（目标）",
        },
        "洪涝灾害": {
            "start": "防汛应急站（起点）",
            "entrance": "园区高地入口",
            "building_entrance": "排水泵站入口",
            "target": "洪涝事故点（目标）",
        },
    }

    return configs.get(incident_type, configs["fire"])


def _find_assembly_points(
    incident_location: Dict[str, float],
    affected_area: Dict[str, Any],
    incident_type: str = "fire"
) -> List[Dict[str, Any]]:
    """
    查找安全集合点

    Args:
        incident_location: 事故位置
        affected_area: 影响范围
        incident_type: 事故类型

    Returns:
        集合点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)
    radius = affected_area.get("radius_meters", 50)

    # 根据事故类型选择集合点配置
    assembly_config = _get_assembly_config(incident_type)

    return [
        {
            "id": 1,
            "name": assembly_config["primary"],
            "type": "primary",
            "x": x + radius * 2,
            "y": y,
            "capacity": 500,
            "facilities": assembly_config["primary_facilities"]
        },
        {
            "id": 2,
            "name": assembly_config["backup"],
            "type": "backup",
            "x": x,
            "y": y + radius * 2,
            "capacity": 200,
            "facilities": assembly_config["backup_facilities"]
        },
    ]


def _get_assembly_config(incident_type: str) -> Dict[str, Any]:
    """根据事故类型获取集合点配置"""
    configs = {
        "fire": {
            "primary": "主集合点 - 北广场",
            "backup": "备用集合点 - 东门",
            "primary_facilities": ["医疗站", "饮水点", "临时厕所"],
            "backup_facilities": ["饮水点"],
        },
        "电气火灾": {
            "primary": "主集合点 - 北广场（断电确认）",
            "backup": "备用集合点 - 东门",
            "primary_facilities": ["医疗站", "饮水点", "临时厕所", "电力监测"],
            "backup_facilities": ["饮水点"],
        },
        "gas_leak": {
            "primary": "上风向主集合点 - 北广场",
            "backup": "上风向备用集合点 - 西北角",
            "primary_facilities": ["医疗站", "气体监测", "防毒面具发放点"],
            "backup_facilities": ["气体监测"],
        },
        "气体泄漏": {
            "primary": "上风向主集合点 - 北广场",
            "backup": "上风向备用集合点 - 西北角",
            "primary_facilities": ["医疗站", "气体监测", "防毒面具发放点"],
            "backup_facilities": ["气体监测"],
        },
        "chemical": {
            "primary": "主集合点 - 洗消区北广场",
            "backup": "备用集合点 - 东门洗消区",
            "primary_facilities": ["医疗站", "洗消站", "防化服发放点", "临时厕所"],
            "backup_facilities": ["饮水点", "洗消站"],
        },
        "化学品泄漏": {
            "primary": "主集合点 - 洗消区北广场",
            "backup": "备用集合点 - 东门洗消区",
            "primary_facilities": ["医疗站", "洗消站", "防化服发放点", "临时厕所"],
            "backup_facilities": ["饮水点", "洗消站"],
        },
        "危化品泄漏": {
            "primary": "主集合点 - 洗消区北广场",
            "backup": "备用集合点 - 东门洗消区",
            "primary_facilities": ["医疗站", "洗消站", "防化服发放点", "临时厕所"],
            "backup_facilities": ["饮水点", "洗消站"],
        },
        "equipment": {
            "primary": "主集合点 - 北广场",
            "backup": "备用集合点 - 东门",
            "primary_facilities": ["医疗站", "饮水点"],
            "backup_facilities": ["饮水点"],
        },
        "设备故障": {
            "primary": "主集合点 - 北广场",
            "backup": "备用集合点 - 东门",
            "primary_facilities": ["医疗站", "饮水点"],
            "backup_facilities": ["饮水点"],
        },
        "power": {
            "primary": "主集合点 - 应急照明广场",
            "backup": "备用集合点 - 东门应急区",
            "primary_facilities": ["医疗站", "应急照明", "发电设备"],
            "backup_facilities": ["应急照明"],
        },
        "电力故障": {
            "primary": "主集合点 - 应急照明广场",
            "backup": "备用集合点 - 东门应急区",
            "primary_facilities": ["医疗站", "应急照明", "发电设备"],
            "backup_facilities": ["应急照明"],
        },
        "water": {
            "primary": "高地集合点 - 北坡",
            "backup": "备用集合点 - 东门高处",
            "primary_facilities": ["医疗站", "抽水泵", "沙袋发放点"],
            "backup_facilities": ["沙袋发放点"],
        },
        "水泄漏": {
            "primary": "高地集合点 - 北坡",
            "backup": "备用集合点 - 东门高处",
            "primary_facilities": ["医疗站", "抽水泵", "沙袋发放点"],
            "backup_facilities": ["沙袋发放点"],
        },
        "洪涝灾害": {
            "primary": "高地集合点 - 北坡防汛区",
            "backup": "备用集合点 - 东门高处防汛区",
            "primary_facilities": ["医疗站", "抽水泵", "沙袋发放点", "防汛物资"],
            "backup_facilities": ["防汛物资"],
        },
    }

    return configs.get(incident_type, configs["fire"])

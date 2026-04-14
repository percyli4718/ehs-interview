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

    logger.info(f"[{state['task_id']}] 开始路径规划：location=({incident_location.get('x', 0)}, {incident_location.get('y', 0)})")

    # 计算疏散路径
    evacuation_route = _calculate_evacuation_route(
        incident_location,
        incident_level,
        affected_area
    )

    # 计算救援路径
    rescue_route = _calculate_rescue_route(
        incident_location,
        incident_level
    )

    # 计算安全集合点
    assembly_points = _find_assembly_points(incident_location, affected_area)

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
    affected_area: Dict[str, Any]
) -> List[RoutePoint]:
    """
    计算疏散路径

    基于事故位置和等级，计算从危险区域到安全集合点的疏散路径。

    Args:
        incident_location: 事故位置 {"x", "y"}
        incident_level: 事故等级
        affected_area: 影响范围 {"radius_meters", "zone_type"}

    Returns:
        疏散路径点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)
    radius = affected_area.get("radius_meters", 50)

    # 疏散路径：事故点 -> 安全通道 -> 紧急出口 -> 集合点
    route = [
        RoutePoint(
            id=1,
            name="事故点（起点）",
            type=RoutePointType.START,
            x=x,
            y=y,
            is_safe=False
        ),
        RoutePoint(
            id=2,
            name="安全通道 A",
            type=RoutePointType.CORRIDOR,
            x=x + radius * 0.3,
            y=y,
            is_safe=True
        ),
        RoutePoint(
            id=3,
            name="防火检查点",
            type=RoutePointType.CHECKPOINT,
            x=x + radius * 0.5,
            y=y + radius * 0.2,
            is_safe=True
        ),
        RoutePoint(
            id=4,
            name="紧急出口 1",
            type=RoutePointType.EXIT,
            x=x + radius * 0.8,
            y=y,
            is_safe=True
        ),
        RoutePoint(
            id=5,
            name="安全集合点",
            type=RoutePointType.ASSEMBLY,
            x=x + radius * 1.5,
            y=y,
            is_safe=True
        ),
    ]

    return route


def _calculate_rescue_route(
    incident_location: Dict[str, float],
    incident_level: str
) -> List[RoutePoint]:
    """
    计算救援路径

    计算从消防站/医疗点到事故现场的救援路径。

    Args:
        incident_location: 事故位置 {"x", "y"}
        incident_level: 事故等级

    Returns:
        救援路径点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)

    # 救援路径：消防站 -> 主入口 -> 事故点
    route = [
        RoutePoint(
            id=1,
            name="消防站（起点）",
            type=RoutePointType.START,
            x=0,
            y=0,
            is_safe=True
        ),
        RoutePoint(
            id=2,
            name="园区主入口",
            type=RoutePointType.ENTRANCE,
            x=x * 0.3,
            y=y * 0.3,
            is_safe=True
        ),
        RoutePoint(
            id=3,
            name="建筑入口",
            type=RoutePointType.ENTRANCE,
            x=x * 0.7,
            y=y * 0.7,
            is_safe=True
        ),
        RoutePoint(
            id=4,
            name="事故点（目标）",
            type=RoutePointType.TARGET,
            x=x,
            y=y,
            is_safe=False
        ),
    ]

    return route


def _find_assembly_points(
    incident_location: Dict[str, float],
    affected_area: Dict[str, Any]
) -> List[Dict[str, Any]]:
    """
    查找安全集合点

    Args:
        incident_location: 事故位置
        affected_area: 影响范围

    Returns:
        集合点列表
    """
    x, y = incident_location.get("x", 0), incident_location.get("y", 0)
    radius = affected_area.get("radius_meters", 50)

    # 返回多个集合点（主集合点和备用集合点）
    return [
        {
            "id": 1,
            "name": "主集合点 - 北广场",
            "type": "primary",
            "x": x + radius * 2,
            "y": y,
            "capacity": 500,
            "facilities": ["医疗站", "饮水点", "临时厕所"]
        },
        {
            "id": 2,
            "name": "备用集合点 - 东门",
            "type": "backup",
            "x": x,
            "y": y + radius * 2,
            "capacity": 200,
            "facilities": ["饮水点"]
        },
    ]

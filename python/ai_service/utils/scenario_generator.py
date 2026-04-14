"""
模拟传感器数据生成器
用于面试演示场景，生成逼真的传感器数据
"""
import random
from typing import Dict, Any, List
from dataclasses import dataclass, asdict
from datetime import datetime


@dataclass
class SensorData:
    """传感器数据"""
    temperature: float  # 温度（°C）
    smoke: float        # 烟雾浓度（0-1）
    gas: float          # 气体浓度（ppm）
    humidity: float     # 湿度（%）
    pressure: float     # 气压（kPa）
    timestamp: str      # 时间戳


@dataclass
class IncidentScenario:
    """事故场景"""
    scenario_id: str
    scenario_name: str
    incident_type: str
    incident_level: str
    location: Dict[str, float]
    sensor_data: SensorData
    description: str


# 预设场景库
SCENARIOS = {
    "fire_warehouse": IncidentScenario(
        scenario_id="fire-001",
        scenario_name="仓库火灾",
        incident_type="fire",
        incident_level="II",
        location={"x": 100.5, "y": 200.3, "z": 0},
        sensor_data=SensorData(
            temperature=75.5,
            smoke=0.85,
            gas=0.12,
            humidity=35.0,
            pressure=101.3,
            timestamp=datetime.now().isoformat()
        ),
        description="某仓库发生锂电池火灾，温度急剧上升，烟雾浓度超标"
    ),
    "gas_leak_factory": IncidentScenario(
        scenario_id="gas-001",
        scenario_name="工厂气体泄漏",
        incident_type="gas_leak",
        incident_level="III",
        location={"x": 50.2, "y": 150.8, "z": 10},
        sensor_data=SensorData(
            temperature=28.0,
            smoke=0.05,
            gas=0.65,
            humidity=60.0,
            pressure=100.8,
            timestamp=datetime.now().isoformat()
        ),
        description="化工厂发生气体泄漏，气体浓度超过安全阈值"
    ),
    "chemical_spill_lab": IncidentScenario(
        scenario_id="chemical-001",
        scenario_name="实验室化学品泄漏",
        incident_type="chemical",
        incident_level="II",
        location={"x": 200.0, "y": 80.5, "z": 5},
        sensor_data=SensorData(
            temperature=25.0,
            smoke=0.02,
            gas=0.08,
            humidity=45.0,
            pressure=101.0,
            timestamp=datetime.now().isoformat()
        ),
        description="实验室发生强酸泄漏，需要紧急处置"
    ),
    "equipment_failure_power": IncidentScenario(
        scenario_id="equipment-001",
        scenario_name="电力设备故障",
        incident_type="equipment",
        incident_level="IV",
        location={"x": 120.0, "y": 180.0, "z": 2},
        sensor_data=SensorData(
            temperature=45.0,
            smoke=0.15,
            gas=0.03,
            humidity=50.0,
            pressure=101.2,
            timestamp=datetime.now().isoformat()
        ),
        description="变电站设备过载，温度异常升高"
    ),
}


def get_scenario(scenario_id: str) -> IncidentScenario:
    """
    获取预设场景

    Args:
        scenario_id: 场景 ID

    Returns:
        IncidentScenario 对象
    """
    return SCENARIOS.get(scenario_id, SCENARIOS["fire_warehouse"])


def list_scenarios() -> List[Dict[str, str]]:
    """
    列出所有可用场景

    Returns:
        场景列表（ID + 名称）
    """
    return [
        {"id": s.scenario_id, "name": s.scenario_name, "type": s.incident_type}
        for s in SCENARIOS.values()
    ]


def generate_random_scenario() -> IncidentScenario:
    """
    生成随机场景（用于压力测试）

    Returns:
        随机生成的 IncidentScenario
    """
    scenario_id = f"random-{random.randint(1000, 9999)}"

    incident_types = ["fire", "gas_leak", "chemical", "equipment"]
    incident_type = random.choice(incident_types)

    # 根据事故类型生成合理的传感器数据
    if incident_type == "fire":
        temperature = random.uniform(60, 120)
        smoke = random.uniform(0.5, 1.0)
        gas = random.uniform(0, 0.2)
    elif incident_type == "gas_leak":
        temperature = random.uniform(20, 40)
        smoke = random.uniform(0, 0.1)
        gas = random.uniform(0.4, 1.0)
    elif incident_type == "chemical":
        temperature = random.uniform(20, 35)
        smoke = random.uniform(0, 0.1)
        gas = random.uniform(0.05, 0.2)
    else:  # equipment
        temperature = random.uniform(40, 80)
        smoke = random.uniform(0.1, 0.3)
        gas = random.uniform(0, 0.1)

    severity = random.randint(1, 4)
    incident_level = {1: "IV", 2: "III", 3: "II", 4: "I"}[severity]

    return IncidentScenario(
        scenario_id=scenario_id,
        scenario_name=f"随机{incident_type}事故",
        incident_type=incident_type,
        incident_level=incident_level,
        location={
            "x": random.uniform(0, 300),
            "y": random.uniform(0, 300),
            "z": random.uniform(0, 20)
        },
        sensor_data=SensorData(
            temperature=temperature,
            smoke=smoke,
            gas=gas,
            humidity=random.uniform(30, 80),
            pressure=random.uniform(100, 102),
            timestamp=datetime.now().isoformat()
        ),
        description=f"随机生成的{incident_type}事故场景"
    )


def scenario_to_dict(scenario: IncidentScenario) -> Dict[str, Any]:
    """
    将场景转换为字典（用于 API 响应）

    Args:
        scenario: IncidentScenario 对象

    Returns:
        字典格式的场景数据
    """
    return {
        "scenario_id": scenario.scenario_id,
        "scenario_name": scenario.scenario_name,
        "incident_type": scenario.incident_type,
        "incident_level": scenario.incident_level,
        "location": scenario.location,
        "sensor_data": asdict(scenario.sensor_data),
        "description": scenario.description,
    }

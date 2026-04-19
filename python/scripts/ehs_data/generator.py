"""EHS synthetic training data generator.

Generates realistic EHS scenario instruction-response pairs for
domain knowledge injection via QLoRA fine-tuning.
"""

import random
from typing import Dict, List, Optional


EHS_INCIDENT_TYPES = [
    "fire", "gas_leak", "chemical_spill", "flood",
    "electrical_failure", "confined_space", "fall_from_height",
    "machinery_injury", "hazmat_exposure", "explosion",
]

EHS_LOCATIONS = [
    "锂电池仓库", "化工生产车间", "变电站", "污水处理站",
    "地下管廊", "喷漆车间", "仓储物流中心", "锅炉房",
    "危化品存储区", "空压机房", "实验室", "配电室",
]

EHS_LEVELS = ["I", "II", "III", "IV"]  # I=highest severity


def generate_ehs_scenario(rng: Optional[random.Random] = None) -> Dict[str, str]:
    """Generate a single synthetic EHS instruction-response training pair.

    Args:
        rng: Optional Random instance for reproducible generation.
             If None, uses the global random module.
    """
    r = rng or random
    incident_type = r.choice(EHS_INCIDENT_TYPES)
    location = r.choice(EHS_LOCATIONS)
    level = r.choice(EHS_LEVELS)
    temp = round(r.uniform(25, 150), 1)
    smoke = round(r.uniform(0.01, 1.0), 2)
    gas = round(r.uniform(0, 0.8), 2)

    scenario_templates = {
        "fire": {
            "instruction": (
                f"{location}发生锂电池火灾，传感器数据显示：温度{temp}°C，"
                f"烟雾浓度{smoke}，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _fire_response(location, level, temp, smoke),
        },
        "gas_leak": {
            "instruction": (
                f"{location}发生气体泄漏事故，传感器数据显示：气体浓度{gas}ppm，"
                f"温度{temp}°C，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _gas_leak_response(location, level, gas),
        },
        "chemical_spill": {
            "instruction": (
                f"{location}发生化学品泄漏，涉及强酸/强碱类物质，"
                f"事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _chemical_response(location, level),
        },
        "flood": {
            "instruction": (
                f"{location}发生内涝积水，水位持续上升，"
                f"事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _flood_response(location, level),
        },
        "electrical_failure": {
            "instruction": (
                f"{location}发生电力设备故障，温度{temp}°C异常升高，"
                f"烟雾浓度{smoke}，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _electrical_response(location, level, temp),
        },
        "confined_space": {
            "instruction": (
                f"在{location}进行有限空间作业时检测到有害气体浓度{gas}ppm，"
                f"氧气含量不足，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _confined_space_response(location, level, gas),
        },
        "fall_from_height": {
            "instruction": (
                f"{location}发生高处坠落事故，一名作业人员从约{r.randint(2, 15)}米处坠落，"
                f"事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _fall_response(location, level),
        },
        "machinery_injury": {
            "instruction": (
                f"{location}发生机械伤害事故，一名作业人员手部被设备夹伤，"
                f"事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _machinery_response(location, level),
        },
        "hazmat_exposure": {
            "instruction": (
                f"{location}发生危险化学品接触事故，{r.randint(1, 3)}名作业人员"
                f"出现皮肤刺激症状，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _hazmat_response(location, level),
        },
        "explosion": {
            "instruction": (
                f"{location}发生爆炸事故，传感器数据显示：温度{temp}°C，"
                f"烟雾浓度{smoke}，事故等级{level}级。请给出应急处置方案。"
            ),
            "response": _explosion_response(location, level, temp),
        },
    }

    return scenario_templates.get(incident_type, scenario_templates["fire"])


def _fire_response(location, level, temp, smoke):
    actions = ["立即启动消防系统", "切断电源", "疏散人员至安全区域"]
    if level in ("I", "II"):
        actions.append("拨打119请求消防支援")
        actions.append("启动厂级应急预案")
    if temp > 100:
        actions.append("温度超过100°C，优先冷却周边危险品容器")
    if smoke > 0.7:
        actions.append("烟雾浓度超标，救援人员必须佩戴正压式呼吸器")
    actions.append("持续监测环境指标，防止复燃")
    actions.append("事故排除后保护现场，配合调查")
    return "\n".join(f"- {a}" for a in actions)


def _gas_leak_response(location, level, gas):
    actions = ["立即启动通风系统", "切断泄漏源阀门"]
    if gas > 0.5:
        actions.append("气体浓度超过安全阈值，人员立即撤离")
        actions.append("设立警戒区域，禁止明火和电器操作")
    if level in ("I", "II"):
        actions.append("启动厂级应急预案，上报安全管理部门")
    actions.append("使用便携式检测仪持续监测泄漏浓度")
    actions.append("确认泄漏停止后进行区域安全评估")
    return "\n".join(f"- {a}" for a in actions)


def _chemical_response(location, level):
    actions = [
        "立即穿戴防化服和防护装备",
        "使用吸附材料控制泄漏范围",
        "用大量清水稀释泄漏区域（确认不会产生剧烈反应）",
    ]
    if level in ("I", "II"):
        actions.append("启动化学品泄漏应急预案")
        actions.append("通知专业危化品处置团队")
    actions.append("将泄漏物收集至专用危废容器")
    actions.append("对受影响区域进行彻底清洗和检测")
    return "\n".join(f"- {a}" for a in actions)


def _flood_response(location, level):
    actions = [
        "启动排水系统，开启所有排水泵",
        "将重要设备和物资转移至高处",
        "检查地下空间人员安全，立即疏散",
    ]
    if level in ("I", "II"):
        actions.append("上报防汛指挥部，请求外部支援")
    actions.append("持续监测水位变化，设置警戒线")
    actions.append("水位下降后进行设备安全检查和消毒")
    return "\n".join(f"- {a}" for a in actions)


def _electrical_response(location, level, temp):
    actions = [
        "立即切断故障设备电源",
        "使用二氧化碳或干粉灭火器（禁止用水）",
        "设置隔离区域，防止触电事故",
    ]
    if temp > 60:
        actions.append(f"设备温度{temp}°C，等待自然冷却后再进行检查")
    if level in ("I", "II"):
        actions.append("上报电力管理部门，安排专业人员检修")
    actions.append("故障排除后进行绝缘电阻测试")
    return "\n".join(f"- {a}" for a in actions)


def _confined_space_response(location, level, gas):
    actions = [
        "立即停止作业，启动强制通风",
        "确认所有人员已撤离有限空间",
        "使用三合一检测仪检测O2、H2S、可燃气体浓度",
    ]
    if gas > 0.3:
        actions.append("有害气体浓度超标，救援人员必须佩戴空气呼吸器")
    if level in ("I", "II"):
        actions.append("启动有限空间事故应急预案")
    actions.append("确认气体浓度合格后重新评估作业条件")
    return "\n".join(f"- {a}" for a in actions)


def _fall_response(location, level):
    actions = [
        "立即拨打120急救电话",
        "不要随意移动伤员，防止二次伤害",
        "检查伤员意识、呼吸和脉搏",
        "如有外伤出血，使用干净布料按压止血",
    ]
    if level in ("I", "II"):
        actions.append("启动高处坠落应急预案")
    actions.append("保护事故现场，设置警戒线")
    actions.append("配合医疗急救人员进行转运")
    return "\n".join(f"- {a}" for a in actions)


def _machinery_response(location, level):
    actions = [
        "立即停机并切断设备电源",
        "小心解除设备对伤员的压迫（不要强行拉扯）",
        "拨打120急救电话",
        "对伤口进行初步包扎止血",
    ]
    if level in ("I", "II"):
        actions.append("启动机械伤害应急预案")
    actions.append("报告安全管理部门，保护事故现场")
    return "\n".join(f"- {a}" for a in actions)


def _hazmat_response(location, level):
    actions = [
        "立即将伤员转移至安全区域",
        "用大量清水冲洗受污染皮肤至少15分钟",
        "脱去受污染的衣物并密封存放",
        "确认化学品MSDS，采取针对性急救措施",
    ]
    if level in ("I", "II"):
        actions.append("启动化学品接触应急预案")
        actions.append("联系职业病防治机构")
    actions.append("记录接触时间和化学品信息供医疗参考")
    return "\n".join(f"- {a}" for a in actions)


def _explosion_response(location, level, temp):
    actions = [
        "立即疏散所有人员至上风向安全区域",
        "切断事故区域电源和气源",
        "拨打119和120",
        "清点人员，确认失踪者可能位置",
    ]
    if level == "I":
        actions.append("启动全厂级应急预案，上报政府应急管理部门")
    elif level == "II":
        actions.append("启动厂级应急预案，上报集团安全管理部门")
    if temp > 80:
        actions.append("注意周边高温设备，防止二次爆炸")
    actions.append("设立警戒区域，禁止无关人员进入")
    actions.append("配合消防和应急部门进行救援")
    return "\n".join(f"- {a}" for a in actions)


def generate_training_data(num_samples: int = 500, seed: int = 42) -> List[Dict[str, str]]:
    """Generate synthetic EHS training samples.

    Args:
        num_samples: Number of instruction-response pairs to generate.
        seed: Random seed for reproducible generation.

    Returns:
        List of dicts with 'instruction' and 'response' keys.
    """
    rng = random.Random(seed)
    data = []
    for _ in range(num_samples):
        sample = generate_ehs_scenario(rng=rng)
        data.append(sample)
    return data


def format_for_sft(sample: Dict[str, str]) -> str:
    """Format an instruction-response pair into a prompt template for SFT."""
    return (
        f"<|user|>\n{sample['instruction']}<|end|>\n"
        f"<|assistant|>\n{sample['response']}<|end|>\n"
    )

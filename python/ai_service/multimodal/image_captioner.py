"""
图像描述提取器

支持两种模式：
1. VLM API 模式：调用 vLLM/OpenAI 兼容 API 提取场景描述
2. Mock 模式：返回逼真的 EHS 场景描述（用于面试演示，无需 GPU）
"""
import copy
import logging
import base64
import os
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

logger = logging.getLogger(__name__)


@dataclass
class MultimodalContext:
    """Structured multimodal context for GraphRAG enhancement."""
    objects: List[str]  # detected objects: ["fire extinguisher", "smoke", "person"]
    actions: List[str]  # detected actions: ["running", "evacuating"]
    hazards: List[str]  # detected hazards: ["smoke", "fire", "water leakage"]
    timestamp: str  # ISO format timestamp
    source_type: str  # "image" or "video"
    summary: str  # human-readable summary


# ============ 模拟 EHS 场景描述（面试演示用） ============

# 预设的 EHS 场景：根据图像文件名关键字匹配
_MOCK_SCENARIOS = {
    "fire": {
        "objects": ["fire extinguisher", "smoke", "fire", "building", "emergency exit"],
        "actions": ["evacuating", "alarm sounding"],
        "hazards": ["smoke", "fire", "structural damage"],
        "summary": "检测到火灾紧急情况。可见烟雾和火焰，灭火器在场但尚未部署，人员正在疏散。",
    },
    "smoke": {
        "objects": ["smoke", "ventilation system", "ceiling", "sprinkler"],
        "actions": ["spreading", "ventilating"],
        "hazards": ["smoke inhalation", "reduced visibility"],
        "summary": "检测到密闭空间内有烟雾。通风系统已启动，天花板可见喷淋装置。",
    },
    "water": {
        "objects": ["water", "pipe", "floor", "valve"],
        "actions": ["leaking", "flooding"],
        "hazards": ["water leakage", "slip hazard", "electrical hazard"],
        "summary": "检测到管道漏水。地面积水造成滑倒风险，附近可能存在电气隐患。",
    },
    "person": {
        "objects": ["person", "hard hat", "safety vest", "machinery"],
        "actions": ["working", "inspecting"],
        "hazards": [],
        "summary": "检测到工作人员，佩戴了正确的个人防护装备（安全帽和安全背心）。正在机械设备附近作业。",
    },
    "vehicle": {
        "objects": ["forklift", "pallet", "warehouse rack", "safety barrier"],
        "actions": ["transporting", "parked"],
        "hazards": ["blocked aisle"],
        "summary": "检测到仓库区域内有叉车作业。正在搬运托盘，安全护栏可见但通道部分被阻塞。",
    },
    "chemical": {
        "objects": ["chemical drum", "warning sign", "spill kit", "containment area"],
        "actions": ["stored"],
        "hazards": ["chemical spill risk", "improper storage"],
        "summary": "检测到化学品存储区域。可见警告标识和泄漏应急处理包，可能存在存储不规范风险。",
    },
}

# 默认场景（文件名不匹配任何关键字时使用）
_DEFAULT_SCENARIO = {
    "objects": ["security camera", "building", "lighting"],
    "actions": ["monitoring"],
    "hazards": [],
    "summary": "标准监控摄像头画面。未检测到立即危险。",
}


def _match_mock_scenario(image_path: str) -> dict:
    """根据图像文件名关键字匹配最合适的模拟场景"""
    basename = os.path.basename(image_path).lower()
    for keyword, scenario in _MOCK_SCENARIOS.items():
        if keyword in basename:
            return copy.deepcopy(scenario)
    return copy.deepcopy(_DEFAULT_SCENARIO)


class ImageCaptioner:
    """
    图像描述提取器

    从图像文件路径或 base64 数据中提取场景描述，
    返回结构化的 MultimodalContext。

    支持 VLM API 模式和 Mock 模式。
    """

    def __init__(
        self,
        vlm_base_url: Optional[str] = None,
        vlm_api_key: Optional[str] = None,
        vlm_model: Optional[str] = None,
        use_mock: Optional[bool] = None,
    ):
        """
        Args:
            vlm_base_url: VLM API base URL（如 http://localhost:8001/v1）
            vlm_api_key: VLM API key
            vlm_model: VLM model name
            use_mock: 强制使用 Mock 模式。None 时自动检测（无 GPU/无 VLM_BASE_URL 则启用 Mock）
        """
        if use_mock is not None:
            self._use_mock = use_mock
        else:
            # 自动检测：没有 VLM base URL 时启用 Mock 模式
            self._use_mock = not (
                vlm_base_url or os.getenv("VLM_BASE_URL") or os.getenv("VLLM_BASE_URL")
            )

        self._client = None
        self._model = vlm_model or os.getenv("VLM_MODEL", "Qwen/Qwen2.5-VL-7B-Instruct")

        if not self._use_mock:
            from openai import AsyncOpenAI
            base_url = vlm_base_url or os.getenv("VLM_BASE_URL", "http://localhost:8001/v1")
            api_key = vlm_api_key or os.getenv("VLM_API_KEY", "empty")
            self._client = AsyncOpenAI(base_url=base_url, api_key=api_key)

        logger.info(
            f"ImageCaptioner initialized: mode={'mock' if self._use_mock else 'vlm'}, "
            f"model={self._model}"
        )

    def _file_to_base64(self, image_path: str) -> str:
        """读取图像文件并转为 base64 字符串"""
        with open(image_path, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")

    def _build_vlm_prompt(self, image_path: str) -> list:
        """构建 VLM 多模态请求"""
        base64_image = self._file_to_base64(image_path)
        return [
            {
                "role": "system",
                "content": (
                    "You are an EHS (Environment, Health, Safety) scene analysis assistant. "
                    "Analyze the image and return a JSON response with the following fields: "
                    '"objects" (list of detected objects, in English), "actions" (list of detected actions, in English), '
                    '"hazards" (list of detected hazards, in English), "summary" (one-sentence human-readable summary, '
                    "MUST be in Chinese/中文)."
                ),
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"},
                    },
                    {
                        "type": "text",
                        "text": "Analyze this EHS surveillance image. Return JSON only.",
                    },
                ],
            },
        ]

    async def caption(self, image_path: str) -> MultimodalContext:
        """
        提取图像的场景描述

        Args:
            image_path: 图像文件路径

        Returns:
            MultimodalContext 结构化上下文

        Raises:
            FileNotFoundError: 图像文件不存在
            Exception: VLM API 调用失败（非 Mock 模式）
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found: {image_path}")

        if self._use_mock:
            return self._mock_caption(image_path)

        return await self._vlm_caption(image_path)

    def _mock_caption(self, image_path: str) -> MultimodalContext:
        """Mock 模式：返回预设的 EHS 场景描述"""
        scenario = _match_mock_scenario(image_path)
        logger.info(f"Mock captioning: {image_path} -> {scenario['summary']}")

        return MultimodalContext(
            objects=scenario["objects"],
            actions=scenario["actions"],
            hazards=scenario["hazards"],
            timestamp=datetime.now().isoformat(),
            source_type="image",
            summary=scenario["summary"],
        )

    async def _vlm_caption(self, image_path: str) -> MultimodalContext:
        """VLM API 模式：调用视觉语言模型提取描述"""
        import json
        import re

        messages = self._build_vlm_prompt(image_path)

        response = await self._client.chat.completions.create(
            model=self._model,
            messages=messages,
            max_tokens=512,
            temperature=0.1,
        )

        content = response.choices[0].message.content.strip()

        # Strip markdown code block wrappers: ```json ... ``` or ``` ... ```
        content = re.sub(r'^```(?:json)?\s*', '', content)
        content = re.sub(r'\s*```$', '', content)
        content = content.strip()

        # 尝试解析 JSON 响应
        try:
            data = json.loads(content)
            return MultimodalContext(
                objects=data.get("objects", []),
                actions=data.get("actions", []),
                hazards=data.get("hazards", []),
                timestamp=datetime.now().isoformat(),
                source_type="image",
                summary=data.get("summary", content),
            )
        except json.JSONDecodeError:
            # 非 JSON 响应，回退到简单解析
            logger.warning(f"VLM response not valid JSON, using raw text: {content[:100]}...")
            return MultimodalContext(
                objects=[],
                actions=[],
                hazards=[],
                timestamp=datetime.now().isoformat(),
                source_type="image",
                summary=content,
            )

    async def close(self):
        """关闭底层 HTTP 连接"""
        if self._client:
            await self._client.close()

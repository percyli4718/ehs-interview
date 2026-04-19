"""
PromptRegistry — 带语义化版本控制的 Prompt 注册表

功能:
- 语义化版本管理：v{major}.{minor}.{patch}
- YAML 模板加载与解析
- 版本 CRUD 操作
- 活跃版本管理
- 模板渲染
"""
from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)

# ─── Constants ───────────────────────────────────────────────────────────

SEMVER_PATTERN = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


# ─── Data structures ────────────────────────────────────────────────────

@dataclass
class PromptVersion:
    """单个 prompt 版本的元数据与内容"""
    prompt_id: str
    name: str
    version: str          # e.g. "v1.0.0"
    content: str
    description: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)
    quality_score: float = 0.0
    is_active: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.prompt_id,
            "name": self.name,
            "version": self.version,
            "content": self.content,
            "metadata": self.metadata,
            "quality_score": self.quality_score,
            "is_active": self.is_active,
        }


# ─── Version parsing ────────────────────────────────────────────────────

def parse_version(version: str) -> tuple[int, int, int]:
    """解析语义化版本字符串，返回 (major, minor, patch) 元组。

    Args:
        version: 版本字符串，如 "v1.0.0"

    Returns:
        (major, minor, patch) 整数元组

    Raises:
        ValueError: 如果版本格式无效
    """
    match = SEMVER_PATTERN.match(version)
    if not match:
        raise ValueError(
            f"Invalid version format: {version!r}. "
            f"Expected format: v{{major}}.{{minor}}.{{patch}}, e.g. v1.0.0"
        )
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def version_sort_key(version: str) -> tuple[int, int, int]:
    """版本排序键函数，用于列表排序。"""
    return parse_version(version)


# ─── PromptRegistry ─────────────────────────────────────────────────────

class PromptRegistry:
    """Prompt 注册表，管理多个 prompt 模板的版本。

    每个 prompt 由 prompt_id 唯一标识，可以有多个版本。
    版本遵循语义化版本号 v{major}.{minor}.{patch}。

    Args:
        prompts_dir: prompt YAML 模板目录路径（可选）

    示例::

        registry = PromptRegistry()
        registry.register("risk_perception", "path/to/template.yaml", "v1.0.0")
        active = registry.get_active_version("risk_perception")
        rendered = registry.render("risk_perception", {"zone": "A"})
    """

    def __init__(self, prompts_dir: Optional[str] = None) -> None:
        # prompt_id -> {version_str -> PromptVersion}
        self._registry: Dict[str, Dict[str, PromptVersion]] = {}
        # prompt_id -> active_version_str
        self._active: Dict[str, str] = {}
        self._prompts_dir = Path(prompts_dir) if prompts_dir else None

    # ── public API ──────────────────────────────────────────────────────

    def register(
        self,
        prompt_id: str,
        yaml_path: str,
        version: str,
        score: Optional[float] = None,
    ) -> PromptVersion:
        """注册一个新的 prompt 版本。

        从 YAML 文件加载模板内容并注册到注册表中。

        Args:
            prompt_id: prompt 唯一标识符
            yaml_path: YAML 模板文件路径
            version: 语义化版本号，如 "v1.0.0"
            score: 质量评分（0-1），None 则使用 YAML 中的值

        Returns:
            注册的 PromptVersion 实例

        Raises:
            ValueError: 如果版本格式无效或文件不存在
        """
        # Validate version format
        parse_version(version)

        yaml_path_obj = Path(yaml_path)
        if not yaml_path_obj.exists():
            raise FileNotFoundError(f"YAML template not found: {yaml_path}")

        template_data = self._load_yaml(yaml_path_obj)

        # Validate required fields
        self._validate_template(template_data, prompt_id, version)

        prompt_version = PromptVersion(
            prompt_id=prompt_id,
            name=template_data.get("name", prompt_id),
            version=version,
            content=template_data.get("content", ""),
            description=template_data.get("metadata", {}).get("description", ""),
            metadata=template_data.get("metadata", {}),
            quality_score=score if score is not None else template_data.get("quality_score", 0.0),
            is_active=(prompt_id not in self._active),
        )

        # Register version
        if prompt_id not in self._registry:
            self._registry[prompt_id] = {}
            self._active[prompt_id] = version  # First version is auto-activated

        self._registry[prompt_id][version] = prompt_version

        logger.info(
            f"[PromptRegistry] Registered {prompt_id}@{version} "
            f"(score={prompt_version.quality_score})"
        )
        return prompt_version

    def get_version(self, prompt_id: str, version: str) -> Optional[PromptVersion]:
        """获取指定版本的 prompt。

        Args:
            prompt_id: prompt 标识符
            version: 版本号

        Returns:
            PromptVersion 实例，不存在则返回 None
        """
        return self._registry.get(prompt_id, {}).get(version)

    def list_versions(self, prompt_id: str) -> List[PromptVersion]:
        """列出某个 prompt 的所有版本（按版本号升序排序）。

        Args:
            prompt_id: prompt 标识符

        Returns:
            PromptVersion 列表，按版本号升序排列
        """
        versions = self._registry.get(prompt_id, {})
        return sorted(versions.values(), key=lambda v: version_sort_key(v.version))

    def get_active_version(self, prompt_id: str) -> Optional[PromptVersion]:
        """获取当前活跃版本的 prompt。

        Args:
            prompt_id: prompt 标识符

        Returns:
            活跃版本的 PromptVersion，不存在则返回 None
        """
        active_version = self._active.get(prompt_id)
        if active_version is None:
            return None
        return self._registry.get(prompt_id, {}).get(active_version)

    def set_active(self, prompt_id: str, version: str) -> bool:
        """设置某个版本为活跃版本。

        Args:
            prompt_id: prompt 标识符
            version: 要设为活跃的版本号

        Returns:
            True 如果设置成功

        Raises:
            ValueError: 如果 prompt 或版本不存在
        """
        if prompt_id not in self._registry:
            raise ValueError(f"Prompt not found: {prompt_id}")
        if version not in self._registry[prompt_id]:
            raise ValueError(
                f"Version {version!r} not found for prompt {prompt_id}. "
                f"Available: {list(self._registry[prompt_id].keys())}"
            )

        # Deactivate previous active version
        old_active = self._active.get(prompt_id)
        if old_active and old_active in self._registry[prompt_id]:
            self._registry[prompt_id][old_active].is_active = False

        # Activate new version
        self._active[prompt_id] = version
        self._registry[prompt_id][version].is_active = True

        logger.info(f"[PromptRegistry] Set active: {prompt_id}@{version}")
        return True

    def render(self, prompt_id: str, variables: Optional[Dict[str, Any]] = None) -> str:
        """渲染活跃版本的 prompt 模板。

        使用 Python str.format 语法替换模板中的变量。

        Args:
            prompt_id: prompt 标识符
            variables: 模板变量字典

        Returns:
            渲染后的 prompt 字符串

        Raises:
            ValueError: 如果 prompt 不存在或无活跃版本
        """
        active = self.get_active_version(prompt_id)
        if active is None:
            raise ValueError(
                f"No active version for prompt: {prompt_id}"
            )

        content = active.content
        if variables:
            content = content.format(**variables)
        return content

    def remove_version(self, prompt_id: str, version: str) -> bool:
        """删除指定版本。

        Args:
            prompt_id: prompt 标识符
            version: 要删除的版本号

        Returns:
            True 如果删除成功

        Raises:
            ValueError: 如果尝试删除活跃版本
        """
        if prompt_id not in self._registry:
            raise ValueError(f"Prompt not found: {prompt_id}")
        if version not in self._registry[prompt_id]:
            raise ValueError(f"Version {version!r} not found for prompt {prompt_id}")

        active_version = self._active.get(prompt_id)
        if version == active_version:
            # If removing active, promote the highest remaining version
            remaining = [v for v in self._registry[prompt_id] if v != version]
            if remaining:
                new_active = max(remaining, key=version_sort_key)
                self.set_active(prompt_id, new_active)
            else:
                del self._active[prompt_id]

        del self._registry[prompt_id][version]

        # Clean up empty prompt entries
        if not self._registry[prompt_id]:
            del self._registry[prompt_id]

        logger.info(f"[PromptRegistry] Removed {prompt_id}@{version}")
        return True

    def get_best_version(self, prompt_id: str) -> Optional[PromptVersion]:
        """获取质量评分最高的版本。

        Args:
            prompt_id: prompt 标识符

        Returns:
            评分最高的 PromptVersion，无版本则返回 None
        """
        versions = self._registry.get(prompt_id, {})
        if not versions:
            return None
        return max(versions.values(), key=lambda v: v.quality_score)

    def discover_templates(self) -> int:
        """自动发现并加载 prompts_dir 下的所有 YAML 模板。

        扫描目录中所有 .yaml 文件，从文件内容提取 id 和 version，
        注册到注册表中。

        Returns:
            成功加载的模板数量
        """
        if not self._prompts_dir or not self._prompts_dir.exists():
            logger.warning(f"[PromptRegistry] Templates dir not found: {self._prompts_dir}")
            return 0

        count = 0
        for yaml_file in sorted(self._prompts_dir.glob("*.yaml")):
            try:
                data = self._load_yaml(yaml_file)
                prompt_id = data.get("id")
                version = data.get("version")
                if prompt_id and version:
                    self.register(prompt_id, str(yaml_file), version)
                    count += 1
            except Exception as e:
                logger.warning(f"[PromptRegistry] Failed to load {yaml_file}: {e}")

        logger.info(f"[PromptRegistry] Discovered {count} templates from {self._prompts_dir}")
        return count

    def list_prompts(self) -> List[Dict[str, Any]]:
        """列出所有已注册的 prompt。

        Returns:
            每个 prompt 的摘要信息（id, name, active_version, total_versions）
        """
        result = []
        for prompt_id, versions in self._registry.items():
            active = self._active.get(prompt_id)
            active_version = versions.get(active)
            result.append({
                "id": prompt_id,
                "name": active_version.name if active_version else "",
                "active_version": active,
                "total_versions": len(versions),
            })
        return sorted(result, key=lambda x: x["id"])

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _load_yaml(yaml_path: Path) -> Dict[str, Any]:
        """加载 YAML 文件并返回解析后的字典。"""
        with open(yaml_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    @staticmethod
    def _validate_template(
        data: Dict[str, Any], expected_id: str, expected_version: str
    ) -> None:
        """验证 YAML 模板包含必需字段且与参数一致。"""
        required = ["id", "version", "content"]
        for field_name in required:
            if field_name not in data:
                raise ValueError(
                    f"YAML template missing required field: {field_name!r}"
                )

        if data["id"] != expected_id:
            raise ValueError(
                f"YAML template id {data['id']!r} does not match "
                f"expected {expected_id!r}"
            )

        if data["version"] != expected_version:
            raise ValueError(
                f"YAML template version {data['version']!r} does not match "
                f"expected {expected_version!r}"
            )

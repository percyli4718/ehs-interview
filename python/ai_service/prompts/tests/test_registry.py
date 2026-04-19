"""
Tests for PromptRegistry — version management, CRUD, YAML loading, rendering
"""
from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
import yaml

from ai_service.prompts.registry import (
    PromptRegistry,
    PromptVersion,
    parse_version,
    version_sort_key,
)


# ─── Fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def registry():
    return PromptRegistry()


@pytest.fixture
def sample_yaml():
    """Create a temporary YAML template file."""
    content = {
        "id": "risk_perception",
        "name": "Risk Perception Agent Prompt",
        "version": "v1.0.0",
        "content": (
            "你是一个风险感知Agent。\n"
            "请分析传感器数据：{sensor_data}\n"
            "并给出评估结果。"
        ),
        "metadata": {
            "agent": "risk_perception",
            "description": "Analyzes sensor data to detect risks",
        },
        "quality_score": 0.0,
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(content, f)
        path = f.name
    yield path
    os.unlink(path)


@pytest.fixture
def sample_yaml_v2():
    """Create a v2 YAML template with improved content."""
    content = {
        "id": "risk_perception",
        "name": "Risk Perception Agent Prompt v2",
        "version": "v1.1.0",
        "content": (
            "你是一个资深EHS风险感知Agent。\n"
            "背景：你是EHS智能安保决策中台的专业分析师。\n"
            "请分析传感器数据：{sensor_data}\n"
            "并给出详细的评估结果和处置建议。\n"
            "输出格式：JSON"
        ),
        "metadata": {
            "agent": "risk_perception",
            "description": "Improved prompt with context and output format",
        },
        "quality_score": 0.6,
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(content, f)
        path = f.name
    yield path
    os.unlink(path)


@pytest.fixture
def sample_yaml_different_id():
    """Create a YAML with a different prompt id."""
    content = {
        "id": "plan_retrieval",
        "name": "Plan Retrieval Agent Prompt",
        "version": "v1.0.0",
        "content": "你是一个预案检索Agent。\n查询关键词：{keywords}",
        "metadata": {
            "agent": "plan_retrieval",
            "description": "Retrieves emergency response plans",
        },
        "quality_score": 0.0,
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(content, f)
        path = f.name
    yield path
    os.unlink(path)


# ─── Version Parsing Tests ──────────────────────────────────────────────

class TestParseVersion:
    """Test semantic version parsing."""

    def test_valid_version(self):
        assert parse_version("v1.0.0") == (1, 0, 0)
        assert parse_version("v0.1.0") == (0, 1, 0)
        assert parse_version("v2.10.3") == (2, 10, 3)
        assert parse_version("v10.20.30") == (10, 20, 30)

    def test_invalid_version_no_v_prefix(self):
        with pytest.raises(ValueError, match="Invalid version format"):
            parse_version("1.0.0")

    def test_invalid_version_missing_parts(self):
        with pytest.raises(ValueError, match="Invalid version format"):
            parse_version("v1.0")
        with pytest.raises(ValueError, match="Invalid version format"):
            parse_version("v1")

    def test_invalid_version_non_numeric(self):
        with pytest.raises(ValueError, match="Invalid version format"):
            parse_version("v1.0.x")
        with pytest.raises(ValueError, match="Invalid version format"):
            parse_version("va.b.c")

    def test_version_sort_key(self):
        versions = ["v1.0.0", "v1.2.0", "v1.1.0", "v2.0.0", "v1.0.1"]
        sorted_versions = sorted(versions, key=version_sort_key)
        assert sorted_versions == ["v1.0.0", "v1.0.1", "v1.1.0", "v1.2.0", "v2.0.0"]


# ─── PromptVersion Tests ────────────────────────────────────────────────

class TestPromptVersion:
    """Test PromptVersion dataclass."""

    def test_to_dict(self):
        pv = PromptVersion(
            prompt_id="risk_perception",
            name="Test Prompt",
            version="v1.0.0",
            content="Hello {name}",
            description="Test",
            metadata={"agent": "test"},
            quality_score=0.75,
            is_active=True,
        )
        d = pv.to_dict()
        assert d["id"] == "risk_perception"
        assert d["name"] == "Test Prompt"
        assert d["version"] == "v1.0.0"
        assert d["content"] == "Hello {name}"
        assert d["quality_score"] == 0.75
        assert d["is_active"] is True
        assert d["metadata"] == {"agent": "test"}


# ─── Registry CRUD Tests ────────────────────────────────────────────────

class TestRegister:
    """Test prompt registration."""

    def test_register_first_version(self, registry, sample_yaml):
        pv = registry.register("risk_perception", sample_yaml, "v1.0.0")
        assert pv.prompt_id == "risk_perception"
        assert pv.version == "v1.0.0"
        assert pv.is_active is True  # First version auto-activated
        assert pv.quality_score == 0.0

    def test_register_multiple_versions(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        pv2 = registry.register("risk_perception", sample_yaml_v2, "v1.1.0")
        assert pv2.is_active is False  # Not auto-activated since v1 exists

    def test_register_different_prompt_ids(self, registry, sample_yaml, sample_yaml_different_id):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("plan_retrieval", sample_yaml_different_id, "v1.0.0")
        assert len(registry.list_versions("risk_perception")) == 1
        assert len(registry.list_versions("plan_retrieval")) == 1

    def test_register_file_not_found(self, registry):
        with pytest.raises(FileNotFoundError):
            registry.register("risk_perception", "/nonexistent/path.yaml", "v1.0.0")

    def test_register_invalid_version_format(self, registry, sample_yaml):
        with pytest.raises(ValueError, match="Invalid version format"):
            registry.register("risk_perception", sample_yaml, "1.0.0")

    def test_register_id_mismatch(self, sample_yaml):
        """YAML id doesn't match provided prompt_id."""
        registry = PromptRegistry()
        with pytest.raises(ValueError, match="does not match expected"):
            registry.register("wrong_id", sample_yaml, "v1.0.0")

    def test_register_version_mismatch(self, registry, sample_yaml):
        """YAML version doesn't match provided version."""
        # Modify the yaml to have different version
        with open(sample_yaml, "r") as f:
            data = yaml.safe_load(f)
        data["version"] = "v2.0.0"
        with open(sample_yaml, "w") as f:
            yaml.dump(data, f)
        with pytest.raises(ValueError, match="does not match expected"):
            registry.register("risk_perception", sample_yaml, "v1.0.0")


class TestGetVersion:
    """Test retrieving specific versions."""

    def test_get_existing_version(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        pv = registry.get_version("risk_perception", "v1.0.0")
        assert pv is not None
        assert pv.version == "v1.0.0"

    def test_get_nonexistent_version(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        assert registry.get_version("risk_perception", "v2.0.0") is None
        assert registry.get_version("nonexistent", "v1.0.0") is None


class TestListVersions:
    """Test listing versions."""

    def test_list_versions_sorted(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("risk_perception", sample_yaml_v2, "v1.1.0")
        versions = registry.list_versions("risk_perception")
        assert len(versions) == 2
        assert versions[0].version == "v1.0.0"
        assert versions[1].version == "v1.1.0"

    def test_list_versions_empty(self, registry):
        assert registry.list_versions("nonexistent") == []


# ─── Active Version Tests ───────────────────────────────────────────────

class TestActiveVersion:
    """Test active version management."""

    def test_first_version_auto_active(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        assert active is not None
        assert active.version == "v1.0.0"
        assert active.is_active is True

    def test_set_active(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("risk_perception", sample_yaml_v2, "v1.1.0")

        # v1.0.0 should still be active
        assert registry.get_active_version("risk_perception").version == "v1.0.0"

        # Switch to v1.1.0
        registry.set_active("risk_perception", "v1.1.0")
        active = registry.get_active_version("risk_perception")
        assert active.version == "v1.1.0"
        assert active.is_active is True

        # v1.0.0 should be deactivated
        v1 = registry.get_version("risk_perception", "v1.0.0")
        assert v1.is_active is False

    def test_set_active_nonexistent_prompt(self, registry):
        with pytest.raises(ValueError, match="Prompt not found"):
            registry.set_active("nonexistent", "v1.0.0")

    def test_set_active_nonexistent_version(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        with pytest.raises(ValueError, match="not found for prompt"):
            registry.set_active("risk_perception", "v9.0.0")

    def test_get_active_no_versions(self, registry):
        assert registry.get_active_version("nonexistent") is None


# ─── Render Tests ───────────────────────────────────────────────────────

class TestRender:
    """Test prompt template rendering."""

    def test_render_with_variables(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        rendered = registry.render("risk_perception", {"sensor_data": "temp=75"})
        assert "temp=75" in rendered
        assert "{sensor_data}" not in rendered

    def test_render_without_variables(self, registry, sample_yaml):
        # Use a template without variables
        content = {
            "id": "test",
            "name": "Test",
            "version": "v1.0.0",
            "content": "Hello world",
            "metadata": {},
            "quality_score": 0.0,
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False
        ) as f:
            yaml.dump(content, f)
            path = f.name
        registry.register("test", path, "v1.0.0")
        os.unlink(path)

        rendered = registry.render("test")
        assert rendered == "Hello world"

    def test_render_no_active_version(self, registry):
        with pytest.raises(ValueError, match="No active version"):
            registry.render("nonexistent")

    def test_render_without_variables_keeps_placeholders(self, registry, sample_yaml):
        """Without variables, str.format keeps the placeholders as-is."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        rendered = registry.render("risk_perception", {})
        # Placeholders remain since no variables were provided
        assert "{sensor_data}" in rendered

    def test_render_partial_variables_raises_key_error(self, registry, sample_yaml):
        """Providing some but not all variables raises KeyError."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        # Provide an unrelated variable, leaving {sensor_data} unresolved
        with pytest.raises(KeyError):
            registry.render("risk_perception", {"unrelated": "value"})


# ─── Remove Version Tests ───────────────────────────────────────────────

class TestRemoveVersion:
    """Test version removal."""

    def test_remove_non_active_version(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("risk_perception", sample_yaml_v2, "v1.1.0")
        registry.remove_version("risk_perception", "v1.1.0")
        assert registry.get_version("risk_perception", "v1.1.0") is None
        assert len(registry.list_versions("risk_perception")) == 1

    def test_remove_active_version_promotes_highest(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("risk_perception", sample_yaml_v2, "v1.1.0")
        registry.set_active("risk_perception", "v1.1.0")
        registry.remove_version("risk_perception", "v1.1.0")

        # v1.0.0 should become active
        active = registry.get_active_version("risk_perception")
        assert active.version == "v1.0.0"

    def test_remove_last_version(self, registry, sample_yaml):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.remove_version("risk_perception", "v1.0.0")
        assert registry.list_versions("risk_perception") == []
        assert registry.get_active_version("risk_perception") is None

    def test_remove_nonexistent_version(self, registry):
        with pytest.raises(ValueError, match="Prompt not found"):
            registry.remove_version("nonexistent", "v1.0.0")


# ─── Best Version Tests ─────────────────────────────────────────────────

class TestBestVersion:
    """Test getting best version by quality score."""

    def test_get_best_version(self, registry, sample_yaml, sample_yaml_v2):
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        registry.register("risk_perception", sample_yaml_v2, "v1.1.0")

        # Manually update scores
        registry._registry["risk_perception"]["v1.0.0"].quality_score = 0.5
        registry._registry["risk_perception"]["v1.1.0"].quality_score = 0.8

        best = registry.get_best_version("risk_perception")
        assert best.version == "v1.1.0"
        assert best.quality_score == 0.8

    def test_get_best_version_empty(self, registry):
        assert registry.get_best_version("nonexistent") is None

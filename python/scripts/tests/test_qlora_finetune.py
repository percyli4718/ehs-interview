"""Tests for QLoRA fine-tuning script data generation functions."""

import sys
from pathlib import Path

import pytest

# Add scripts directory to path
scripts_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(scripts_dir))

from ehs_data.generator import (
    generate_ehs_scenario,
    generate_training_data,
    format_for_sft,
    _fire_response,
    _gas_leak_response,
    _chemical_response,
    _flood_response,
    _electrical_response,
    _confined_space_response,
    _fall_response,
    _machinery_response,
    _hazmat_response,
    _explosion_response,
)


RESPONSE_FUNCTIONS = [
    _fire_response,
    _gas_leak_response,
    _chemical_response,
    _flood_response,
    _electrical_response,
    _confined_space_response,
    _fall_response,
    _machinery_response,
    _hazmat_response,
    _explosion_response,
]


class TestGenerateEhsScenario:
    """Tests for single scenario generation."""

    def test_returns_dict(self):
        scenario = generate_ehs_scenario()
        assert isinstance(scenario, dict)

    def test_has_instruction_and_response(self):
        scenario = generate_ehs_scenario()
        assert "instruction" in scenario
        assert "response" in scenario

    def test_instruction_non_empty(self):
        scenario = generate_ehs_scenario()
        assert len(scenario["instruction"]) > 10

    def test_response_non_empty(self):
        scenario = generate_ehs_scenario()
        assert len(scenario["response"]) > 10

    def test_contains_ehs_keywords(self):
        """Every EHS instruction should mention key terms."""
        scenario = generate_ehs_scenario()
        instruction = scenario["instruction"]
        assert any(kw in instruction for kw in ["事故", "处置", "应急", "安全"])

    def test_response_has_bullet_points(self):
        """Response should contain actionable items with bullet points."""
        scenario = generate_ehs_scenario()
        response = scenario["response"]
        assert "- " in response
        assert len(response.split("\n")) >= 3


class TestGenerateTrainingData:
    """Tests for batch training data generation."""

    def test_returns_list(self):
        data = generate_training_data(num_samples=50)
        assert isinstance(data, list)
        assert len(data) == 50

    def test_all_samples_valid(self):
        data = generate_training_data(num_samples=20)
        for sample in data:
            assert "instruction" in sample
            assert "response" in sample
            assert len(sample["instruction"]) > 10
            assert len(sample["response"]) > 10

    def test_deterministic_with_seed(self):
        """With seed=42 set in the function, two calls should produce same data."""
        data1 = generate_training_data(num_samples=10)
        data2 = generate_training_data(num_samples=10)
        assert data1 == data2

    def test_diversity(self):
        """Generated data should contain varied incident types."""
        data = generate_training_data(num_samples=100)
        incident_keywords = [
            "火灾", "泄漏", "化学品", "内涝", "电力",
            "有限空间", "坠落", "机械", "危化品", "爆炸",
        ]
        found_types = set()
        for sample in data:
            for keyword in incident_keywords:
                if keyword in sample["instruction"]:
                    found_types.add(keyword)
        # Should see at least 5 different incident types out of 100 samples
        assert len(found_types) >= 5

    def test_zero_samples(self):
        data = generate_training_data(num_samples=0)
        assert data == []


class TestFormatForSft:
    """Tests for SFT prompt formatting."""

    def test_contains_user_and_assistant(self):
        sample = generate_ehs_scenario()
        formatted = format_for_sft(sample)
        assert "user" in formatted
        assert "assistant" in formatted

    def test_contains_instruction(self):
        sample = generate_ehs_scenario()
        formatted = format_for_sft(sample)
        assert sample["instruction"] in formatted

    def test_contains_response(self):
        sample = generate_ehs_scenario()
        formatted = format_for_sft(sample)
        assert sample["response"] in formatted


class TestResponseFunctions:
    """Tests for individual response generator functions."""

    def test_all_produce_valid_output(self):
        """Each response function should return non-empty multi-line text."""
        # _fire_response takes 4 args (location, level, temp, smoke), rest take 2-3
        for func in RESPONSE_FUNCTIONS:
            if func is _fire_response:
                result = func("测试区域", "II", 50.0, 0.5)
            elif func is _fall_response or func is _machinery_response or func is _hazmat_response:
                result = func("测试区域", "II")
            elif func in (_chemical_response, _flood_response):
                result = func("测试区域", "II")
            else:
                result = func("测试区域", "II", 50.0)
            assert isinstance(result, str)
            assert len(result) > 20
            assert "- " in result

    def test_level_i_triggers_escalation(self):
        """Level I should trigger higher-level emergency response."""
        result = _fire_response("仓库", "I", 120.0, 0.9)
        assert "119" in result or "应急" in result

    def test_high_temp_triggers_cooling_action(self):
        result = _fire_response("仓库", "III", 150.0, 0.3)
        assert "100" in result or "冷却" in result

    def test_high_smoke_triggers_ppe_action(self):
        result = _fire_response("仓库", "III", 50.0, 0.85)
        assert "呼吸器" in result

    def test_high_gas_triggers_evacuation(self):
        result = _gas_leak_response("工厂", "III", 0.7)
        assert "撤离" in result

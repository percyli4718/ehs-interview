"""Tests for EHS Ontology — entity classes, relation constraints, validation."""
import pytest

from ai_service.rag.ontology.ehs_ontology import (
    EntityClass,
    INFERENCE_RULES,
    NER_PROMPT_TEMPLATE,
    RELATION_PROMPT_TEMPLATE,
    RELATIONSHIP_CONSTRAINTS,
    RelationshipType,
    validate_relation,
)


class TestEntityClass:
    def test_all_entity_classes_exist(self):
        """All 10 EHS entity types are defined."""
        expected = {
            "Hazard", "Equipment", "Location", "Person",
            "Procedure", "Chemical", "RiskLevel",
            "AssemblyPoint", "Regulation", "Event",
        }
        actual = {e.value for e in EntityClass}
        assert actual == expected


class TestRelationshipConstraints:
    def test_all_relations_have_constraints(self):
        """Every relation type has a constraint defined."""
        for rt in RelationshipType:
            assert rt in RELATIONSHIP_CONSTRAINTS, f"Missing constraint for {rt}"

    def test_mitigates_domain_range(self):
        """MITIGATES: Procedure → Hazard only."""
        c = RELATIONSHIP_CONSTRAINTS[RelationshipType.MITIGATES]
        assert EntityClass.PROCEDURE in c.domain
        assert EntityClass.HAZARD in c.range
        assert EntityClass.EQUIPMENT not in c.domain

    def test_has_risk_constraint(self):
        """HAS_RISK: Location → Hazard only."""
        c = RELATIONSHIP_CONSTRAINTS[RelationshipType.HAS_RISK]
        assert EntityClass.LOCATION in c.domain
        assert EntityClass.HAZARD in c.range


class TestValidateRelation:
    def test_valid_relation(self):
        """Valid: Procedure MITIGATES Hazard."""
        valid, error = validate_relation(
            EntityClass.PROCEDURE,
            RelationshipType.MITIGATES,
            EntityClass.HAZARD,
        )
        assert valid is True
        assert error is None

    def test_invalid_domain(self):
        """Invalid: Equipment cannot MITIGATES (wrong domain)."""
        valid, error = validate_relation(
            EntityClass.EQUIPMENT,
            RelationshipType.MITIGATES,
            EntityClass.HAZARD,
        )
        assert valid is False
        assert "主体类型不合法" in error

    def test_invalid_range(self):
        """Invalid: Procedure MITIGATES Location (wrong range)."""
        valid, error = validate_relation(
            EntityClass.PROCEDURE,
            RelationshipType.MITIGATES,
            EntityClass.LOCATION,
        )
        assert valid is False
        assert "客体类型不合法" in error

    def test_unknown_relation(self):
        """Unknown relationType returns invalid."""
        valid, error = validate_relation(
            EntityClass.HAZARD,
            "NOT_A_RELATION",
            EntityClass.EQUIPMENT,
        )
        assert valid is False


class TestInferenceRules:
    def test_rules_defined(self):
        """At least 3 inference rules exist."""
        assert len(INFERENCE_RULES) >= 3

    def test_rule_has_cypher(self):
        """Each rule has a Cypher query."""
        for rule in INFERENCE_RULES:
            assert rule.cypher
            assert "MATCH" in rule.cypher


class TestPromptTemplates:
    def test_ner_template(self):
        """NER prompt template has system prompt and examples."""
        assert NER_PROMPT_TEMPLATE.system_prompt
        assert len(NER_PROMPT_TEMPLATE.examples) >= 2

    def test_relation_template(self):
        """Relation prompt template has system prompt."""
        assert RELATION_PROMPT_TEMPLATE.system_prompt

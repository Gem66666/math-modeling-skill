from __future__ import annotations

import pytest

from tools.benchmark_evaluator.evaluator import determine_level, evaluate


@pytest.fixture
def rubric() -> dict:
    return {
        "benchmark": {
            "id": "TEST",
            "name": "测试评分规则",
        },
        "criteria": [
            {
                "id": "criterion_a",
                "name": "评分项 A",
                "weight": 60,
            },
            {
                "id": "criterion_b",
                "name": "评分项 B",
                "weight": 40,
            },
        ],
        "veto_conditions": [
            {
                "id": "no_validation",
                "description": "没有验证方案",
            }
        ],
        "decision_rules": [
            {
                "score_range": "90-100",
                "level": "优秀",
            },
            {
                "score_range": "80-89",
                "level": "良好",
            },
            {
                "score_range": "60-79",
                "level": "基本合格",
            },
            {
                "score_range": "0-59",
                "level": "不合格",
            },
        ],
    }


def test_determine_level() -> None:
    rules = [
        {"score_range": "90-100", "level": "优秀"},
        {"score_range": "80-89", "level": "良好"},
        {"score_range": "60-79", "level": "基本合格"},
        {"score_range": "0-59", "level": "不合格"},
    ]

    assert determine_level(95, rules) == "优秀"
    assert determine_level(85, rules) == "良好"
    assert determine_level(70, rules) == "基本合格"
    assert determine_level(50, rules) == "不合格"


def test_evaluate_calculates_total_score(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": 50,
            "criterion_b": 35,
        },
        "veto_conditions_triggered": [],
        "major_strengths": ["结构清楚"],
        "major_risks": ["敏感性分析不足"],
        "recommended_improvements": ["补充扰动实验"],
    }

    result = evaluate(rubric, assessment)

    assert result["benchmark_id"] == "TEST"
    assert result["total_score"] == 85
    assert result["raw_level"] == "良好"
    assert result["final_level"] == "良好"
    assert result["veto_conditions_triggered"] == []


def test_veto_condition_forces_failure(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": 60,
            "criterion_b": 40,
        },
        "veto_conditions_triggered": ["no_validation"],
    }

    result = evaluate(rubric, assessment)

    assert result["total_score"] == 100
    assert result["raw_level"] == "优秀"
    assert result["final_level"] == "不合格"
    assert result["veto_conditions_triggered"] == [
        {
            "id": "no_validation",
            "description": "没有验证方案",
        }
    ]


def test_missing_score_defaults_to_zero(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": 45,
        },
        "veto_conditions_triggered": [],
    }

    result = evaluate(rubric, assessment)

    assert result["total_score"] == 45
    assert result["final_level"] == "不合格"


def test_score_cannot_exceed_weight(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": 61,
            "criterion_b": 40,
        },
        "veto_conditions_triggered": [],
    }

    with pytest.raises(ValueError, match="超过权重"):
        evaluate(rubric, assessment)


def test_score_cannot_be_negative(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": -1,
            "criterion_b": 40,
        },
        "veto_conditions_triggered": [],
    }

    with pytest.raises(ValueError, match="不能小于 0"):
        evaluate(rubric, assessment)


def test_unknown_veto_condition_is_rejected(rubric: dict) -> None:
    assessment = {
        "criterion_scores": {
            "criterion_a": 50,
            "criterion_b": 30,
        },
        "veto_conditions_triggered": ["unknown_veto"],
    }

    with pytest.raises(ValueError, match="存在未知否决条件"):
        evaluate(rubric, assessment)
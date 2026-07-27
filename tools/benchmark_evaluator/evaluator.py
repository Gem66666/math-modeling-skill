from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import yaml


def load_yaml(path: Path) -> dict[str, Any]:
    """读取 YAML 评分规则。"""
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    if not isinstance(data, dict):
        raise ValueError(f"YAML 顶层结构必须是对象：{path}")

    return data


def load_json(path: Path) -> dict[str, Any]:
    """读取 JSON 评分输入。"""
    with path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    if not isinstance(data, dict):
        raise ValueError(f"JSON 顶层结构必须是对象：{path}")

    return data


def determine_level(
    total_score: float,
    decision_rules: list[dict[str, Any]],
) -> str:
    """根据总分确定等级。"""
    for rule in decision_rules:
        score_range = str(rule["score_range"])
        lower_text, upper_text = score_range.split("-", maxsplit=1)

        lower = float(lower_text)
        upper = float(upper_text)

        if lower <= total_score <= upper:
            return str(rule["level"])

    return "未定义"


def evaluate(
    rubric: dict[str, Any],
    assessment: dict[str, Any],
) -> dict[str, Any]:
    """根据评分规则计算总分并检查否决条件。"""
    criteria = rubric.get("criteria", [])
    veto_conditions = rubric.get("veto_conditions", [])
    decision_rules = rubric.get("decision_rules", [])

    submitted_scores = assessment.get("criterion_scores", {})
    triggered_veto_ids = set(
        assessment.get("veto_conditions_triggered", [])
    )

    if not isinstance(submitted_scores, dict):
        raise ValueError("criterion_scores 必须是对象。")

    criterion_results: list[dict[str, Any]] = []
    total_score = 0.0

    for criterion in criteria:
        criterion_id = str(criterion["id"])
        criterion_name = str(criterion["name"])
        weight = float(criterion["weight"])

        raw_score = submitted_scores.get(criterion_id, 0)
        score = float(raw_score)

        if score < 0:
            raise ValueError(
                f"{criterion_id} 的得分不能小于 0。"
            )

        if score > weight:
            raise ValueError(
                f"{criterion_id} 的得分 {score} 超过权重 {weight}。"
            )

        total_score += score

        criterion_results.append(
            {
                "id": criterion_id,
                "name": criterion_name,
                "score": score,
                "weight": weight,
            }
        )

    valid_veto_ids = {
        str(item["id"]): item for item in veto_conditions
    }

    unknown_veto_ids = triggered_veto_ids - set(valid_veto_ids)
    if unknown_veto_ids:
        unknown_text = ", ".join(sorted(unknown_veto_ids))
        raise ValueError(f"存在未知否决条件：{unknown_text}")

    triggered_vetoes = [
        {
            "id": veto_id,
            "description": str(valid_veto_ids[veto_id]["description"]),
        }
        for veto_id in sorted(triggered_veto_ids)
    ]

    raw_level = determine_level(total_score, decision_rules)

    final_level = "不合格" if triggered_vetoes else raw_level

    return {
        "benchmark_id": rubric["benchmark"]["id"],
        "benchmark_name": rubric["benchmark"]["name"],
        "total_score": total_score,
        "criterion_scores": criterion_results,
        "veto_conditions_triggered": triggered_vetoes,
        "raw_level": raw_level,
        "final_level": final_level,
        "major_strengths": assessment.get("major_strengths", []),
        "major_risks": assessment.get("major_risks", []),
        "recommended_improvements": assessment.get(
            "recommended_improvements",
            [],
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="根据 YAML 评分规则评价数学建模方案。"
    )
    parser.add_argument(
        "--rubric",
        required=True,
        type=Path,
        help="评分规则 YAML 文件路径。",
    )
    parser.add_argument(
        "--assessment",
        required=True,
        type=Path,
        help="评分输入 JSON 文件路径。",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="评价结果 JSON 输出路径；不填写则输出到终端。",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    rubric = load_yaml(args.rubric)
    assessment = load_json(args.assessment)
    result = evaluate(rubric, assessment)

    result_text = json.dumps(
        result,
        ensure_ascii=False,
        indent=2,
    )

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(result_text + "\n", encoding="utf-8")
        print(f"评价结果已保存：{args.output}")
    else:
        print(result_text)


if __name__ == "__main__":
    main()
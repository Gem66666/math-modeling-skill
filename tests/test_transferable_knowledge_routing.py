from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DISTILLATION = ROOT / "references/personal/workflow/case-knowledge-distillation.md"
SPATIAL_GRID = ROOT / "references/personal/data-types/spatial-grid-data.md"
COVERAGE_GATE = (
    ROOT / "references/personal/method-gates/coverage-path-planning-gate.md"
)
ACCEPTANCE_GATE = (
    ROOT / "references/personal/method-gates/acceptance-sampling-gate.md"
)
MULTI_STAGE_GATE = (
    ROOT
    / "references/personal/method-gates/multi-stage-quality-decision-gate.md"
)
UNCERTAINTY_GATE = (
    ROOT
    / "references/personal/method-gates/uncertainty-to-decision-gate.md"
)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_transferable_resources_exist_and_are_routed() -> None:
    for path in (
        DISTILLATION,
        SPATIAL_GRID,
        COVERAGE_GATE,
        ACCEPTANCE_GATE,
        MULTI_STAGE_GATE,
        UNCERTAINTY_GATE,
    ):
        assert path.is_file(), f"缺少通用知识文件：{path}"

    skill_text = read_text(ROOT / "SKILL.md")
    assert "case-knowledge-distillation.md" in skill_text
    assert "spatial-grid-data.md" in skill_text
    assert "coverage-path-planning-gate.md" in skill_text
    assert "acceptance-sampling-gate.md" in skill_text
    assert "multi-stage-quality-decision-gate.md" in skill_text
    assert "uncertainty-to-decision-gate.md" in skill_text


def test_cases_point_to_general_knowledge_before_domain_details() -> None:
    case_2022 = read_text(ROOT / "cases/CUMCM2022C/README.md")
    case_2023 = read_text(ROOT / "cases/CUMCM2023B/README.md")

    assert "compositional-data.md" in case_2022
    assert "statistical-test-gates.md" in case_2022
    assert "supervised-label-gate.md" in case_2022

    spatial_position = case_2023.index("spatial-grid-data.md")
    multibeam_position = case_2023.index("multibeam-geometry-gate.md")
    assert spatial_position < multibeam_position
    assert "coverage-path-planning-gate.md" in case_2023

    case_2024 = read_text(ROOT / "cases/CUMCM2024B/README.md")
    assert "acceptance-sampling-gate.md" in case_2024
    assert "multi-stage-quality-decision-gate.md" in case_2024
    assert "uncertainty-to-decision-gate.md" in case_2024


def test_general_references_do_not_embed_case_identifiers_or_results() -> None:
    generic_text = "\n".join(
        read_text(path)
        for path in (
            DISTILLATION,
            SPATIAL_GRID,
            COVERAGE_GATE,
            ACCEPTANCE_GATE,
            MULTI_STAGE_GATE,
            UNCERTAINTY_GATE,
        )
    )

    forbidden_case_specific_tokens = (
        "CUMCM2022",
        "CUMCM2023",
        "CUMCM2024",
        "308800",
        "34 条测线",
        "(109,16)",
    )
    for token in forbidden_case_specific_tokens:
        assert token not in generic_text

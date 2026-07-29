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
DYNAMIC_SCHEDULING_GATE = (
    ROOT
    / "references/personal/method-gates/discrete-event-scheduling-gate.md"
)
ROLLING_HORIZON_GATE = (
    ROOT
    / "references/personal/method-gates/rolling-horizon-rescheduling-gate.md"
)
STOCHASTIC_SIMULATION_GATE = (
    ROOT
    / "references/personal/method-gates/stochastic-simulation-validation-gate.md"
)
VISIBILITY_GATE = (
    ROOT
    / "references/personal/method-gates/visibility-occlusion-geometry-gate.md"
)
INTERVAL_UNION_GATE = (
    ROOT
    / "references/personal/method-gates/interval-union-objective-gate.md"
)
MIXED_COORDINATION_GATE = (
    ROOT
    / "references/personal/method-gates/mixed-discrete-continuous-coordination-gate.md"
)
MECHANISTIC_PDE_GATE = (
    ROOT
    / "references/personal/method-gates/mechanistic-pde-modeling-gate.md"
)
INVERSE_PARAMETER_GATE = (
    ROOT
    / "references/personal/method-gates/inverse-parameter-identifiability-gate.md"
)
PDE_VERIFICATION_GATE = (
    ROOT
    / "references/personal/method-gates/pde-discretization-verification-gate.md"
)
SIMULATION_DESIGN_GATE = (
    ROOT
    / "references/personal/method-gates/simulation-constrained-design-gate.md"
)
FIELD_SNAPSHOT_TOOL = ROOT / "tools/field_snapshot_audit/SKILL.md"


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
        DYNAMIC_SCHEDULING_GATE,
        ROLLING_HORIZON_GATE,
        STOCHASTIC_SIMULATION_GATE,
        VISIBILITY_GATE,
        INTERVAL_UNION_GATE,
        MIXED_COORDINATION_GATE,
        MECHANISTIC_PDE_GATE,
        INVERSE_PARAMETER_GATE,
        PDE_VERIFICATION_GATE,
        SIMULATION_DESIGN_GATE,
        FIELD_SNAPSHOT_TOOL,
    ):
        assert path.is_file(), f"缺少通用知识文件：{path}"

    skill_text = read_text(ROOT / "SKILL.md")
    assert "case-knowledge-distillation.md" in skill_text
    assert "spatial-grid-data.md" in skill_text
    assert "coverage-path-planning-gate.md" in skill_text
    assert "acceptance-sampling-gate.md" in skill_text
    assert "multi-stage-quality-decision-gate.md" in skill_text
    assert "uncertainty-to-decision-gate.md" in skill_text
    assert "discrete-event-scheduling-gate.md" in skill_text
    assert "rolling-horizon-rescheduling-gate.md" in skill_text
    assert "stochastic-simulation-validation-gate.md" in skill_text
    assert "tools/schedule_validator/SKILL.md" in skill_text
    assert "visibility-occlusion-geometry-gate.md" in skill_text
    assert "interval-union-objective-gate.md" in skill_text
    assert "mixed-discrete-continuous-coordination-gate.md" in skill_text
    assert "tools/interval_union/SKILL.md" in skill_text
    assert "mechanistic-pde-modeling-gate.md" in skill_text
    assert "inverse-parameter-identifiability-gate.md" in skill_text
    assert "pde-discretization-verification-gate.md" in skill_text
    assert "simulation-constrained-design-gate.md" in skill_text
    assert "tools/field_snapshot_audit/SKILL.md" in skill_text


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

    case_2018 = read_text(ROOT / "cases/CUMCM2018B/README.md")
    general_positions = [
        case_2018.index("discrete-event-scheduling-gate.md"),
        case_2018.index("rolling-horizon-rescheduling-gate.md"),
        case_2018.index("stochastic-simulation-validation-gate.md"),
    ]
    case_detail_position = case_2018.index("source-evidence.md")
    assert max(general_positions) < case_detail_position

    case_2025 = read_text(ROOT / "cases/CUMCM2025A/README.md")
    general_positions_2025 = [
        case_2025.index("visibility-occlusion-geometry-gate.md"),
        case_2025.index("interval-union-objective-gate.md"),
        case_2025.index("mixed-discrete-continuous-coordination-gate.md"),
        case_2025.index("tools/interval_union/SKILL.md"),
    ]
    case_detail_position_2025 = case_2025.index("source-evidence.md")
    assert max(general_positions_2025) < case_detail_position_2025

    case_2018a = read_text(ROOT / "cases/CUMCM2018A/README.md")
    general_positions_2018a = [
        case_2018a.index("mechanistic-pde-modeling-gate.md"),
        case_2018a.index("inverse-parameter-identifiability-gate.md"),
        case_2018a.index("pde-discretization-verification-gate.md"),
        case_2018a.index("simulation-constrained-design-gate.md"),
        case_2018a.index("tools/field_snapshot_audit/SKILL.md"),
    ]
    case_detail_position_2018a = case_2018a.index("source-evidence.md")
    assert max(general_positions_2018a) < case_detail_position_2018a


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
            DYNAMIC_SCHEDULING_GATE,
            ROLLING_HORIZON_GATE,
            STOCHASTIC_SIMULATION_GATE,
            VISIBILITY_GATE,
            INTERVAL_UNION_GATE,
            MIXED_COORDINATION_GATE,
            MECHANISTIC_PDE_GATE,
            INVERSE_PARAMETER_GATE,
            PDE_VERIFICATION_GATE,
            SIMULATION_DESIGN_GATE,
        )
    )

    forbidden_case_specific_tokens = (
        "CUMCM2022",
        "CUMCM2023",
        "CUMCM2024",
        "308800",
        "34 条测线",
        "(109,16)",
        "RGV",
        "CNC",
        "8 小时",
        "1% 故障",
        "CUMCM2025",
        "FY1",
        "M1",
        "烟幕",
        "CUMCM2018",
        "CUMCM2020",
        "高温作业服",
        "炉温曲线",
        "allresults",
        "117.41",
        "17.6mm",
    )
    for token in forbidden_case_specific_tokens:
        assert token not in generic_text


def test_new_gates_include_transfer_scenarios_and_stop_conditions() -> None:
    for path in (
        VISIBILITY_GATE,
        INTERVAL_UNION_GATE,
        MIXED_COORDINATION_GATE,
        MECHANISTIC_PDE_GATE,
        INVERSE_PARAMETER_GATE,
        PDE_VERIFICATION_GATE,
        SIMULATION_DESIGN_GATE,
    ):
        text = read_text(path)
        assert "强制停止条件" in text
        assert "跨题迁移" in text
        assert text.count("### ") >= 2


def test_2025_case_preserves_evidence_boundaries() -> None:
    evidence = read_text(ROOT / "cases/CUMCM2025A/source-evidence.md")
    assert "空白结果模板" in evidence
    assert "不是训练数据或历史最优解" in evidence
    assert "示意而非真实答案" in evidence
    assert "未证明任何元启发式达到全局最优" in evidence


def test_2018a_case_preserves_evidence_boundaries() -> None:
    evidence = read_text(ROOT / "cases/CUMCM2018A/source-evidence.md")
    assert "输出模板" in evidence
    assert "不是已计算结果、训练标签或论文复现证据" in evidence
    assert "两份 `.dat` 都是仿真输出，不是独立测量数据" in evidence
    assert "同一曲线不能同时充当标定和独立验证" in read_text(
        ROOT / "cases/CUMCM2018A/oral-defense-card.md"
    )
    assert "未证明任一论文的参数具有唯一可辨识性" in evidence
    assert "未证明任何离散搜索达到连续全局最优" in evidence

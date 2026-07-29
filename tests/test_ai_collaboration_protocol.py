from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = (
    ROOT / "references/personal/workflow/ai-collaboration-protocol.md"
)
ROLE_FILES = (
    ROOT / "references/roles/建模手/SKILL.md",
    ROOT / "references/roles/编程手/SKILL.md",
    ROOT / "references/roles/论文手/SKILL.md",
)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_protocol_exists_and_is_progressively_routed() -> None:
    assert PROTOCOL.is_file()
    protocol_name = "ai-collaboration-protocol.md"

    assert protocol_name in read_text(ROOT / "SKILL.md")
    assert protocol_name in read_text(ROOT / "references/README.md")
    assert protocol_name in read_text(ROOT / "references/personal/README.md")
    for role in ROLE_FILES:
        assert protocol_name in read_text(role)


def test_protocol_defines_stage_contract_and_evidence_boundaries() -> None:
    text = read_text(PROTOCOL)
    required_tokens = (
        "通用输入契约",
        "停止条件",
        "阶段输出契约",
        "Claim-Evidence",
        "[FACT]",
        "[RUN]",
        "[ASSUMPTION]",
        "[UNKNOWN]",
        "[EXAMPLE]",
        "READY",
        "NEEDS_EVIDENCE",
        "BLOCKED",
        "不得补造",
    )
    for token in required_tokens:
        assert token in text


def test_protocol_rejects_mega_prompt_failure_modes() -> None:
    text = read_text(PROTOCOL)
    required_safeguards = (
        "一次生成整题",
        "强制使用两个模型",
        "固定要求若干假设、公式、图表、参考文献或篇幅",
        "未运行代码",
        "未经核验",
        "示例数字",
        "第三方网站",
    )
    for safeguard in required_safeguards:
        assert safeguard in text


def test_protocol_is_generic_and_does_not_copy_source_marketing() -> None:
    text = read_text(PROTOCOL)
    forbidden_source_tokens = (
        "数学建模老哥",
        "519167146",
        "豆包",
        "doc2x.noedgeai.com",
        "国家级一等奖",
        "2025数学建模交流群",
    )
    for token in forbidden_source_tokens:
        assert token not in text


def test_roles_preserve_stage_boundaries() -> None:
    modeling, programming, writing = (read_text(path) for path in ROLE_FILES)

    assert "事实、来源、假设、推断或未知" in modeling
    assert "先给简单可解释基线" in modeling
    assert "可执行模型合同" in programming
    assert "示例数字、空白模板和假设数据" in programming
    assert "Claim-Evidence" in writing
    assert "提示词示例补造数字" in writing

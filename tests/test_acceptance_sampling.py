import math
from pathlib import Path

import pytest

from tools.acceptance_sampling.plan import (
    binomial_cdf,
    find_single_sampling_plan,
    sprt_boundaries,
)


ROOT = Path(__file__).resolve().parents[1]


def test_historical_plan_regression() -> None:
    plan = find_single_sampling_plan(
        p0=0.10,
        p1=0.20,
        alpha=0.05,
        beta=0.10,
    )

    assert plan.sample_size == 109
    assert plan.accept_max == 16
    assert plan.reject_min == 17
    assert plan.acceptance_at_p0 >= 0.95
    assert plan.acceptance_at_p1 <= 0.10


def test_binomial_cdf_boundary_values() -> None:
    assert binomial_cdf(-1, 10, 0.3) == 0.0
    assert binomial_cdf(10, 10, 0.3) == 1.0
    assert binomial_cdf(0, 2, 0.5) == pytest.approx(0.25)


def test_invalid_quality_region_is_rejected() -> None:
    with pytest.raises(ValueError, match="p0 < p1"):
        find_single_sampling_plan(
            p0=0.10,
            p1=0.10,
            alpha=0.05,
            beta=0.10,
        )


def test_sample_limit_failure_is_explicit() -> None:
    with pytest.raises(ValueError, match="未找到"):
        find_single_sampling_plan(
            p0=0.10,
            p1=0.20,
            alpha=0.05,
            beta=0.10,
            max_sample_size=10,
        )


def test_sprt_boundaries_and_increments() -> None:
    result = sprt_boundaries(
        p0=0.10,
        p1=0.20,
        alpha=0.05,
        beta=0.10,
    )

    assert result.lower_likelihood_ratio == pytest.approx(0.10 / 0.95)
    assert result.upper_likelihood_ratio == pytest.approx(0.90 / 0.05)
    assert result.log_increment_defect == pytest.approx(math.log(2.0))
    assert result.log_increment_conforming < 0


def test_general_gate_is_not_case_specific() -> None:
    gate = (
        ROOT
        / "references/personal/method-gates/acceptance-sampling-gate.md"
    ).read_text(encoding="utf-8")

    assert "CUMCM2024" not in gate
    assert "(109,16)" not in gate.replace(" ", "")
    for scenario in ("医疗", "审计", "内容质量"):
        assert scenario in gate

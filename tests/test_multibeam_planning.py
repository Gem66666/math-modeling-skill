from __future__ import annotations

import pytest

from tools.multibeam_geometry.planning import (
    plan_parallel_contour_lines,
    validate_parallel_plan,
)


NAUTICAL_MILE = 1852


def _question_three_plan(target_overlap: float = 0.10):
    return plan_parallel_contour_lines(
        cross_track_width=4 * NAUTICAL_MILE,
        along_track_length=2 * NAUTICAL_MILE,
        center_depth=110,
        slope_degrees=1.5,
        opening_degrees=120,
        target_overlap=target_overlap,
    )


def test_question_three_baseline_has_34_lines() -> None:
    plan = _question_three_plan()

    assert len(plan.lines) == 34
    assert plan.total_length == pytest.approx(34 * 2 * NAUTICAL_MILE)


def test_question_three_plan_covers_both_boundaries() -> None:
    plan = _question_three_plan()
    validation = validate_parallel_plan(plan, slope_degrees=1.5)

    assert plan.lines[0].left_edge == pytest.approx(0, abs=1e-9)
    assert plan.lines[-1].right_edge >= 4 * NAUTICAL_MILE
    assert validation.west_gap == pytest.approx(0)
    assert validation.east_gap == pytest.approx(0)
    assert validation.internal_gap_total == pytest.approx(0)
    assert validation.fully_covered


def test_all_positions_increase_and_depths_decrease() -> None:
    plan = _question_three_plan()
    positions = [line.position for line in plan.lines]
    depths = [line.depth for line in plan.lines]

    assert positions == sorted(positions)
    assert len(set(positions)) == len(positions)
    assert depths == sorted(depths, reverse=True)


def test_all_overlap_rates_match_target() -> None:
    plan = _question_three_plan()
    validation = validate_parallel_plan(plan, slope_degrees=1.5)

    assert validation.overlap_within_bounds
    assert validation.overlap_rates
    assert all(
        rate == pytest.approx(0.10, abs=1e-12)
        for rate in validation.overlap_rates
    )


def test_lower_overlap_uses_no_more_lines_in_fixed_baseline() -> None:
    low_overlap = _question_three_plan(0.10)
    high_overlap = _question_three_plan(0.20)

    assert len(low_overlap.lines) <= len(high_overlap.lines)
    assert low_overlap.total_length <= high_overlap.total_length


@pytest.mark.parametrize("target_overlap", [0.09, 0.21])
def test_overlap_outside_competition_range_is_rejected(
    target_overlap: float,
) -> None:
    with pytest.raises(ValueError, match="target_overlap"):
        _question_three_plan(target_overlap)


def test_iteration_limit_prevents_silent_nontermination() -> None:
    with pytest.raises(RuntimeError, match="max_lines"):
        plan_parallel_contour_lines(
            cross_track_width=4 * NAUTICAL_MILE,
            along_track_length=2 * NAUTICAL_MILE,
            center_depth=110,
            slope_degrees=1.5,
            opening_degrees=120,
            target_overlap=0.10,
            max_lines=2,
        )

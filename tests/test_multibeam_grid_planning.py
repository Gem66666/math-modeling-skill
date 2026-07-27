from __future__ import annotations

from math import tan, radians

import pytest

from tools.multibeam_geometry.grid_planning import (
    GridLinePlan,
    GridSurveyLine,
    evaluate_grid_plan,
    plan_banded_grid_lines,
    plan_parallel_grid_lines,
    terrain_swath_interval,
)
from tools.multibeam_geometry.terrain import BathymetryGrid


def _flat_grid(width: float = 1000, height: float = 500) -> BathymetryGrid:
    x = tuple(width * index / 10 for index in range(11))
    y = tuple(height * index / 5 for index in range(6))
    return BathymetryGrid(
        x=x,
        y=y,
        depths=tuple(tuple(100.0 for _ in x) for _ in y),
    )


def test_flat_bottom_swath_matches_beam_geometry() -> None:
    grid = _flat_grid()

    interval = terrain_swath_interval(
        grid,
        line_x=500,
        y=250,
        opening_degrees=120,
    )

    half_width = 100 * tan(radians(60))
    assert interval.left == pytest.approx(500 - half_width)
    assert interval.right == pytest.approx(500 + half_width)


def test_swath_uses_first_intersection_on_nonmonotonic_bottom() -> None:
    x = (0.0, 10.0, 20.0, 30.0)
    y = (0.0, 10.0)
    grid = BathymetryGrid(
        x=x,
        y=y,
        depths=(
            (5.0, 5.0, 30.0, 5.0),
            (5.0, 5.0, 30.0, 5.0),
        ),
    )

    interval = terrain_swath_interval(
        grid,
        line_x=0,
        y=5,
        opening_degrees=90,
    )

    assert interval.left == pytest.approx(0)
    assert interval.right == pytest.approx(5)


def test_conservative_plan_covers_flat_grid_at_target_overlap() -> None:
    grid = _flat_grid()

    plan = plan_parallel_grid_lines(
        grid,
        opening_degrees=120,
        target_minimum_overlap=0.10,
        position_tolerance=0.001,
    )
    metrics = evaluate_grid_plan(grid, plan)

    assert len(plan.lines) == 4
    assert metrics.uncovered_area_percentage == pytest.approx(0, abs=1e-8)
    assert metrics.minimum_overlap >= 0.10 - 1e-5
    assert metrics.maximum_overlap <= 0.20
    assert metrics.overlap_above_limit_length == pytest.approx(0)


def test_evaluation_detects_gap_area() -> None:
    grid = _flat_grid(width=1000, height=500)
    plan = GridLinePlan(
        opening_degrees=120,
        target_minimum_overlap=0.10,
        lines=(
            GridSurveyLine(x=100, y_start=0, y_stop=500),
            GridSurveyLine(x=900, y_start=0, y_stop=500),
        ),
    )

    metrics = evaluate_grid_plan(grid, plan)

    assert metrics.uncovered_area > 0
    assert metrics.uncovered_area_percentage > 0
    assert metrics.minimum_overlap < 0


def test_evaluation_counts_each_excessive_pair_along_track() -> None:
    grid = _flat_grid(width=1000, height=500)
    plan = GridLinePlan(
        opening_degrees=120,
        target_minimum_overlap=0.10,
        lines=(
            GridSurveyLine(x=100, y_start=0, y_stop=500),
            GridSurveyLine(x=200, y_start=0, y_stop=500),
            GridSurveyLine(x=900, y_start=0, y_stop=500),
        ),
    )

    metrics = evaluate_grid_plan(grid, plan)

    assert metrics.overlap_above_limit_length == pytest.approx(500)


def test_grid_plan_rejects_duplicate_lines_in_same_band() -> None:
    grid = _flat_grid()
    plan = GridLinePlan(
        opening_degrees=120,
        target_minimum_overlap=0.10,
        lines=(
            GridSurveyLine(x=500, y_start=0, y_stop=500),
            GridSurveyLine(x=500, y_start=0, y_stop=500),
        ),
    )

    with pytest.raises(ValueError, match="严格递增"):
        evaluate_grid_plan(grid, plan)


def test_bands_reduce_length_when_depth_changes_by_y() -> None:
    x = tuple(1000 * index / 10 for index in range(11))
    y = tuple(100 * index for index in range(11))
    depths = tuple(
        tuple(50.0 if row < 5 else 150.0 for _ in x)
        for row in range(11)
    )
    grid = BathymetryGrid(x=x, y=y, depths=depths)

    full_height = plan_parallel_grid_lines(grid)
    banded = plan_banded_grid_lines(grid, band_height_cells=5)
    metrics = evaluate_grid_plan(grid, banded)

    assert banded.band_count == 2
    assert banded.total_length < full_height.total_length
    assert metrics.uncovered_area_percentage == pytest.approx(0, abs=1e-8)

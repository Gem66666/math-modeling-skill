from __future__ import annotations

import math

import pytest
from openpyxl import Workbook, load_workbook

from tools.multibeam_geometry.terrain import (
    NAUTICAL_MILE,
    BathymetryGrid,
    bilinear_depth,
    find_saddle_candidates,
    fit_plane,
    load_cumcm2023b_grid,
    partition_by_plane_error,
)


def _plane_grid() -> BathymetryGrid:
    x = (0.0, 100.0, 200.0)
    y = (0.0, 100.0, 200.0)
    depths = tuple(
        tuple(50 + 0.01 * x_value + 0.02 * y_value for x_value in x)
        for y_value in y
    )
    return BathymetryGrid(x=x, y=y, depths=depths)


def _write_attachment(path, missing: bool = False) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet["A1"] = "海水深度/m"
    sheet["C1"] = "横向坐标/NM（由西向东）"
    sheet["A3"] = "纵向坐标/NM（由南向北）"
    x_values = [0.0, 0.02, 0.04]
    y_values = [0.0, 0.02, 0.04]
    for index, value in enumerate(x_values, start=3):
        sheet.cell(row=2, column=index, value=value)
    for row, y_value in enumerate(y_values, start=3):
        sheet.cell(row=row, column=2, value=y_value)
        for column, x_value in enumerate(x_values, start=3):
            value = 20 + x_value + 2 * y_value
            sheet.cell(row=row, column=column, value=value)
    if missing:
        sheet.cell(row=4, column=4).value = None
    workbook.save(path)


def test_attachment_loader_preserves_units_and_shape(tmp_path) -> None:
    path = tmp_path / "附件.xlsx"
    _write_attachment(path)

    grid = load_cumcm2023b_grid(path)

    assert grid.shape == (3, 3)
    assert grid.x == pytest.approx((0, 0.02 * NAUTICAL_MILE, 0.04 * NAUTICAL_MILE))
    assert grid.y == pytest.approx((0, 0.02 * NAUTICAL_MILE, 0.04 * NAUTICAL_MILE))
    assert grid.depths[2][2] == pytest.approx(20.12)


def test_attachment_loader_rejects_missing_depth(tmp_path) -> None:
    path = tmp_path / "附件.xlsx"
    _write_attachment(path, missing=True)

    with pytest.raises(ValueError, match="空值"):
        load_cumcm2023b_grid(path)


def test_loader_does_not_modify_source_workbook(tmp_path) -> None:
    path = tmp_path / "附件.xlsx"
    _write_attachment(path)

    load_cumcm2023b_grid(path)
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        assert workbook.active["D4"].value == pytest.approx(20.06)
    finally:
        workbook.close()


def test_bilinear_interpolation_recovers_plane() -> None:
    grid = _plane_grid()

    depth = bilinear_depth(grid, x=50, y=150)

    assert depth == pytest.approx(53.5)


def test_bilinear_interpolation_rejects_outside_point() -> None:
    with pytest.raises(ValueError, match="范围之外"):
        bilinear_depth(_plane_grid(), x=-1, y=100)


def test_plane_fit_recovers_coefficients_and_contour_direction() -> None:
    fit = fit_plane(_plane_grid())

    assert fit.intercept == pytest.approx(50)
    assert fit.slope_x == pytest.approx(0.01)
    assert fit.slope_y == pytest.approx(0.02)
    assert fit.rmse == pytest.approx(0, abs=1e-12)
    assert fit.max_abs_error == pytest.approx(0, abs=1e-12)
    gradient_heading = math.degrees(math.atan2(0.02, 0.01)) % 180
    assert fit.contour_heading_degrees == pytest.approx(
        (gradient_heading + 90) % 180
    )


def test_saddle_detector_finds_stationary_saddle() -> None:
    coordinates = tuple(float(value) for value in range(5))
    depths = tuple(
        tuple(
            100 + 0.1 * ((x - 2) ** 2 - (y - 2) ** 2)
            for x in coordinates
        )
        for y in coordinates
    )
    grid = BathymetryGrid(
        x=coordinates,
        y=coordinates,
        depths=depths,
    )

    candidates = find_saddle_candidates(grid, limit=1)

    assert len(candidates) == 1
    assert candidates[0].x == pytest.approx(2)
    assert candidates[0].y == pytest.approx(2)
    assert candidates[0].gradient_magnitude == pytest.approx(0)
    assert candidates[0].hessian_determinant < 0


def test_plane_has_no_saddle_candidates() -> None:
    assert find_saddle_candidates(_plane_grid()) == ()


def test_plane_error_partition_splits_curved_surface() -> None:
    coordinates = tuple(float(value) for value in range(9))
    depths = tuple(
        tuple(50 + 0.2 * x * x + 0.05 * y for x in coordinates)
        for y in coordinates
    )
    grid = BathymetryGrid(
        x=coordinates,
        y=coordinates,
        depths=depths,
    )

    regions = partition_by_plane_error(
        grid,
        max_rmse=0.3,
        max_abs_error=0.6,
        minimum_rows=2,
        minimum_columns=2,
    )

    assert len(regions) > 1
    assert all(region.fit.sample_count >= 4 for region in regions)
    assert all(region.accepted for region in regions)


def test_saddle_forces_local_refinement_even_with_loose_error_limits() -> None:
    coordinates = tuple(float(value) for value in range(9))
    depths = tuple(
        tuple(
            100 + 0.01 * ((x - 4) ** 2 - (y - 4) ** 2)
            for x in coordinates
        )
        for y in coordinates
    )
    grid = BathymetryGrid(
        x=coordinates,
        y=coordinates,
        depths=depths,
    )
    saddle = find_saddle_candidates(grid, limit=1)

    regions = partition_by_plane_error(
        grid,
        max_rmse=100,
        max_abs_error=100,
        saddles=saddle,
        maximum_saddle_extent=2,
        minimum_rows=2,
        minimum_columns=2,
    )

    saddle_regions = [region for region in regions if region.contains_saddle]
    assert len(regions) > 1
    assert len(saddle_regions) == 1
    saddle_region = saddle_regions[0]
    width = grid.x[saddle_region.column_stop - 1] - grid.x[
        saddle_region.column_start
    ]
    height = grid.y[saddle_region.row_stop - 1] - grid.y[
        saddle_region.row_start
    ]
    assert max(width, height) <= 2

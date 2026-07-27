from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from math import atan, atan2, degrees, hypot, isfinite
from pathlib import Path
from typing import Iterable, Sequence


NAUTICAL_MILE = 1852.0
_EPSILON = 1e-12


@dataclass(frozen=True)
class BathymetryGrid:
    """以米为水平坐标、以正数表示水深的规则网格。"""

    x: tuple[float, ...]
    y: tuple[float, ...]
    depths: tuple[tuple[float, ...], ...]

    def __post_init__(self) -> None:
        if len(self.x) < 2 or len(self.y) < 2:
            raise ValueError("网格的 x、y 方向都至少需要两个坐标。")
        if any(right <= left for left, right in zip(self.x, self.x[1:])):
            raise ValueError("x 坐标必须严格递增。")
        if any(top <= bottom for bottom, top in zip(self.y, self.y[1:])):
            raise ValueError("y 坐标必须严格递增。")
        if len(self.depths) != len(self.y):
            raise ValueError("水深矩阵行数必须等于 y 坐标数。")
        if any(len(row) != len(self.x) for row in self.depths):
            raise ValueError("水深矩阵列数必须等于 x 坐标数。")
        if any(
            not isfinite(value) or value <= 0
            for row in self.depths
            for value in row
        ):
            raise ValueError("全部水深必须是有限正数。")

    @property
    def shape(self) -> tuple[int, int]:
        return len(self.y), len(self.x)


@dataclass(frozen=True)
class PlaneFit:
    """局部平面 depth = intercept + slope_x*x + slope_y*y。"""

    intercept: float
    slope_x: float
    slope_y: float
    rmse: float
    max_abs_error: float
    sample_count: int

    @property
    def slope_degrees(self) -> float:
        return degrees(atan(hypot(self.slope_x, self.slope_y)))

    @property
    def contour_heading_degrees(self) -> float:
        heading = degrees(atan2(self.slope_x, -self.slope_y))
        return heading % 180

    def predict(self, x: float, y: float) -> float:
        return self.intercept + self.slope_x * x + self.slope_y * y


@dataclass(frozen=True)
class SaddleCandidate:
    """由低梯度和负 Hessian 行列式共同识别的鞍点候选。"""

    row: int
    column: int
    x: float
    y: float
    depth: float
    gradient_magnitude: float
    hessian_determinant: float


@dataclass(frozen=True)
class TerrainRegion:
    """递归矩形分区及其局部平面拟合证据。"""

    row_start: int
    row_stop: int
    column_start: int
    column_stop: int
    fit: PlaneFit
    accepted: bool
    contains_saddle: bool

    @property
    def shape(self) -> tuple[int, int]:
        return (
            self.row_stop - self.row_start,
            self.column_stop - self.column_start,
        )


def load_cumcm2023b_grid(
    path: str | Path,
    nautical_mile: float = NAUTICAL_MILE,
) -> BathymetryGrid:
    """读取 2023 B 题附件的坐标表，并严格拒绝空水深单元格。"""
    if nautical_mile <= 0:
        raise ValueError("nautical_mile 必须大于 0。")

    from openpyxl import load_workbook

    workbook = load_workbook(
        filename=Path(path),
        read_only=True,
        data_only=True,
    )
    try:
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        if len(rows) < 4 or len(rows[1]) < 4:
            raise ValueError("工作表结构不符合 2023 B 题附件格式。")
        x_values: list[float] = []
        for column, value in enumerate(rows[1][2:], start=3):
            if value is None:
                break
            x_values.append(_as_number(value, f"第 2 行第 {column} 列横坐标"))
        if len(x_values) < 2:
            raise ValueError("未读取到足够的横向坐标。")

        y_values: list[float] = []
        depth_rows: list[tuple[float, ...]] = []
        for row, values in enumerate(rows[2:], start=3):
            y_value = values[1] if len(values) > 1 else None
            if y_value is None:
                break
            y_values.append(_as_number(y_value, f"第 {row} 行纵坐标"))
            depths: list[float] = []
            for offset in range(len(x_values)):
                cell_value = (
                    values[2 + offset]
                    if len(values) > 2 + offset
                    else None
                )
                if cell_value is None:
                    raise ValueError(
                        f"水深网格存在空值：第 {row} 行第 {3 + offset} 列。"
                    )
                depths.append(
                    _as_number(
                        cell_value,
                        f"第 {row} 行第 {3 + offset} 列水深",
                    )
                )
            depth_rows.append(tuple(depths))
    finally:
        workbook.close()

    return BathymetryGrid(
        x=tuple(value * nautical_mile for value in x_values),
        y=tuple(value * nautical_mile for value in y_values),
        depths=tuple(depth_rows),
    )


def bilinear_depth(grid: BathymetryGrid, x: float, y: float) -> float:
    """在规则网格内部进行双线性插值；这不是缺失值填补。"""
    if not grid.x[0] <= x <= grid.x[-1]:
        raise ValueError("x 位于网格范围之外。")
    if not grid.y[0] <= y <= grid.y[-1]:
        raise ValueError("y 位于网格范围之外。")

    column = min(max(bisect_right(grid.x, x) - 1, 0), len(grid.x) - 2)
    row = min(max(bisect_right(grid.y, y) - 1, 0), len(grid.y) - 2)
    x0, x1 = grid.x[column], grid.x[column + 1]
    y0, y1 = grid.y[row], grid.y[row + 1]
    tx = (x - x0) / (x1 - x0)
    ty = (y - y0) / (y1 - y0)
    lower = (
        grid.depths[row][column] * (1 - tx)
        + grid.depths[row][column + 1] * tx
    )
    upper = (
        grid.depths[row + 1][column] * (1 - tx)
        + grid.depths[row + 1][column + 1] * tx
    )
    return lower * (1 - ty) + upper * ty


def fit_plane(
    grid: BathymetryGrid,
    row_start: int = 0,
    row_stop: int | None = None,
    column_start: int = 0,
    column_stop: int | None = None,
) -> PlaneFit:
    """以最小二乘法拟合指定矩形子网格。"""
    row_stop = len(grid.y) if row_stop is None else row_stop
    column_stop = len(grid.x) if column_stop is None else column_stop
    _validate_region(
        grid,
        row_start,
        row_stop,
        column_start,
        column_stop,
    )

    samples = [
        (grid.x[column], grid.y[row], grid.depths[row][column])
        for row in range(row_start, row_stop)
        for column in range(column_start, column_stop)
    ]
    n = float(len(samples))
    sum_x = sum(x for x, _, _ in samples)
    sum_y = sum(y for _, y, _ in samples)
    sum_z = sum(z for _, _, z in samples)
    sum_xx = sum(x * x for x, _, _ in samples)
    sum_xy = sum(x * y for x, y, _ in samples)
    sum_yy = sum(y * y for _, y, _ in samples)
    sum_xz = sum(x * z for x, _, z in samples)
    sum_yz = sum(y * z for _, y, z in samples)
    intercept, slope_x, slope_y = _solve_linear_system(
        [
            [n, sum_x, sum_y],
            [sum_x, sum_xx, sum_xy],
            [sum_y, sum_xy, sum_yy],
        ],
        [sum_z, sum_xz, sum_yz],
    )
    errors = [
        z - (intercept + slope_x * x + slope_y * y)
        for x, y, z in samples
    ]
    rmse = (sum(error * error for error in errors) / len(errors)) ** 0.5
    return PlaneFit(
        intercept=intercept,
        slope_x=slope_x,
        slope_y=slope_y,
        rmse=rmse,
        max_abs_error=max(abs(error) for error in errors),
        sample_count=len(samples),
    )


def find_saddle_candidates(
    grid: BathymetryGrid,
    limit: int = 10,
    minimum_separation_cells: int = 2,
    minimum_negative_determinant: float = 1e-16,
) -> tuple[SaddleCandidate, ...]:
    """按梯度从小到大返回负 Hessian 行列式的候选点。"""
    if limit <= 0:
        raise ValueError("limit 必须大于 0。")
    if minimum_separation_cells < 0:
        raise ValueError("minimum_separation_cells 不能小于 0。")
    if minimum_negative_determinant < 0:
        raise ValueError("minimum_negative_determinant 不能小于 0。")

    candidates: list[SaddleCandidate] = []
    for row in range(1, len(grid.y) - 1):
        for column in range(1, len(grid.x) - 1):
            dx = grid.x[column + 1] - grid.x[column - 1]
            dy = grid.y[row + 1] - grid.y[row - 1]
            gx = (
                grid.depths[row][column + 1]
                - grid.depths[row][column - 1]
            ) / dx
            gy = (
                grid.depths[row + 1][column]
                - grid.depths[row - 1][column]
            ) / dy
            half_dx = dx / 2
            half_dy = dy / 2
            dxx = (
                grid.depths[row][column + 1]
                - 2 * grid.depths[row][column]
                + grid.depths[row][column - 1]
            ) / (half_dx * half_dx)
            dyy = (
                grid.depths[row + 1][column]
                - 2 * grid.depths[row][column]
                + grid.depths[row - 1][column]
            ) / (half_dy * half_dy)
            dxy = (
                grid.depths[row + 1][column + 1]
                - grid.depths[row + 1][column - 1]
                - grid.depths[row - 1][column + 1]
                + grid.depths[row - 1][column - 1]
            ) / (dx * dy)
            determinant = dxx * dyy - dxy * dxy
            if determinant < -minimum_negative_determinant:
                candidates.append(
                    SaddleCandidate(
                        row=row,
                        column=column,
                        x=grid.x[column],
                        y=grid.y[row],
                        depth=grid.depths[row][column],
                        gradient_magnitude=hypot(gx, gy),
                        hessian_determinant=determinant,
                    )
                )

    candidates.sort(key=lambda item: item.gradient_magnitude)
    selected: list[SaddleCandidate] = []
    for candidate in candidates:
        if all(
            max(
                abs(candidate.row - chosen.row),
                abs(candidate.column - chosen.column),
            )
            > minimum_separation_cells
            for chosen in selected
        ):
            selected.append(candidate)
            if len(selected) == limit:
                break
    return tuple(selected)


def partition_by_plane_error(
    grid: BathymetryGrid,
    max_rmse: float,
    max_abs_error: float,
    saddles: Iterable[SaddleCandidate] = (),
    maximum_saddle_extent: float | None = None,
    minimum_rows: int = 8,
    minimum_columns: int = 8,
    max_depth: int = 12,
) -> tuple[TerrainRegion, ...]:
    """按拟合误差递归二分，并对大范围鞍点分区强制细化。"""
    if max_rmse <= 0 or max_abs_error <= 0:
        raise ValueError("拟合误差阈值必须大于 0。")
    if minimum_rows < 2 or minimum_columns < 2:
        raise ValueError("最小分区行列数都不能小于 2。")
    if max_depth < 0:
        raise ValueError("max_depth 不能小于 0。")
    if maximum_saddle_extent is not None and maximum_saddle_extent <= 0:
        raise ValueError("maximum_saddle_extent 必须大于 0。")

    saddle_items = tuple(saddles)
    regions: list[TerrainRegion] = []

    def visit(
        row_start: int,
        row_stop: int,
        column_start: int,
        column_stop: int,
        depth: int,
    ) -> None:
        fit = fit_plane(
            grid,
            row_start,
            row_stop,
            column_start,
            column_stop,
        )
        contained_saddles = tuple(
            saddle
            for saddle in saddle_items
            if row_start <= saddle.row < row_stop
            and column_start <= saddle.column < column_stop
        )
        width = grid.x[column_stop - 1] - grid.x[column_start]
        height = grid.y[row_stop - 1] - grid.y[row_start]
        saddle_requires_split = bool(
            contained_saddles
            and maximum_saddle_extent is not None
            and max(width, height) > maximum_saddle_extent
        )
        errors_accepted = (
            fit.rmse <= max_rmse
            and fit.max_abs_error <= max_abs_error
        )
        if errors_accepted and not saddle_requires_split:
            regions.append(
                TerrainRegion(
                    row_start=row_start,
                    row_stop=row_stop,
                    column_start=column_start,
                    column_stop=column_stop,
                    fit=fit,
                    accepted=True,
                    contains_saddle=bool(contained_saddles),
                )
            )
            return

        can_split_rows = row_stop - row_start >= 2 * minimum_rows
        can_split_columns = (
            column_stop - column_start >= 2 * minimum_columns
        )
        if depth >= max_depth or not (can_split_rows or can_split_columns):
            regions.append(
                TerrainRegion(
                    row_start=row_start,
                    row_stop=row_stop,
                    column_start=column_start,
                    column_stop=column_stop,
                    fit=fit,
                    accepted=False,
                    contains_saddle=bool(contained_saddles),
                )
            )
            return

        split_columns = (
            can_split_columns
            and (not can_split_rows or width >= height)
        )
        if split_columns:
            middle = (column_start + column_stop) // 2
            visit(row_start, row_stop, column_start, middle, depth + 1)
            visit(row_start, row_stop, middle, column_stop, depth + 1)
        else:
            middle = (row_start + row_stop) // 2
            visit(row_start, middle, column_start, column_stop, depth + 1)
            visit(middle, row_stop, column_start, column_stop, depth + 1)

    visit(0, len(grid.y), 0, len(grid.x), 0)
    return tuple(regions)


def _as_number(value: object, label: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} 不能是布尔值。")
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{label} 必须是数值。") from error
    if not isfinite(number):
        raise ValueError(f"{label} 必须是有限数值。")
    return number


def _validate_region(
    grid: BathymetryGrid,
    row_start: int,
    row_stop: int,
    column_start: int,
    column_stop: int,
) -> None:
    if not 0 <= row_start < row_stop <= len(grid.y):
        raise ValueError("行范围无效。")
    if not 0 <= column_start < column_stop <= len(grid.x):
        raise ValueError("列范围无效。")
    if row_stop - row_start < 2 or column_stop - column_start < 2:
        raise ValueError("局部平面拟合至少需要 2×2 个网格点。")


def _solve_linear_system(
    matrix: Sequence[Sequence[float]],
    vector: Sequence[float],
) -> tuple[float, float, float]:
    augmented = [
        [float(value) for value in row] + [float(result)]
        for row, result in zip(matrix, vector)
    ]
    size = 3
    for pivot in range(size):
        pivot_row = max(
            range(pivot, size),
            key=lambda row: abs(augmented[row][pivot]),
        )
        if abs(augmented[pivot_row][pivot]) <= _EPSILON:
            raise ValueError("局部坐标不足以确定唯一拟合平面。")
        augmented[pivot], augmented[pivot_row] = (
            augmented[pivot_row],
            augmented[pivot],
        )
        divisor = augmented[pivot][pivot]
        augmented[pivot] = [
            value / divisor for value in augmented[pivot]
        ]
        for row in range(size):
            if row == pivot:
                continue
            factor = augmented[row][pivot]
            augmented[row] = [
                current - factor * base
                for current, base in zip(
                    augmented[row],
                    augmented[pivot],
                )
            ]
    return tuple(row[-1] for row in augmented)  # type: ignore[return-value]

from __future__ import annotations

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite, radians, tan
from typing import Iterable, Sequence

from tools.multibeam_geometry.geometry import SwathInterval
from tools.multibeam_geometry.terrain import BathymetryGrid


_EPSILON = 1e-9


@dataclass(frozen=True)
class GridSurveyLine:
    """规则网格海域内一条南北向直线测线。"""

    x: float
    y_start: float
    y_stop: float

    @property
    def length(self) -> float:
        return self.y_stop - self.y_start


@dataclass(frozen=True)
class GridLinePlan:
    """基于原始水深网格生成的平行测线基线。"""

    opening_degrees: float
    target_minimum_overlap: float
    lines: tuple[GridSurveyLine, ...]
    planning_method: str = "full-height-parallel"
    band_count: int = 1

    @property
    def total_length(self) -> float:
        return sum(line.length for line in self.lines)


@dataclass(frozen=True)
class GridPlanMetrics:
    """问题四三项指标及用于审计的重叠范围。"""

    total_length: float
    uncovered_area: float
    uncovered_area_percentage: float
    overlap_above_limit_length: float
    minimum_overlap: float
    maximum_overlap: float
    evaluation_cell_count: int


@dataclass(frozen=True)
class _DepthProfile:
    y: float
    depths: tuple[float, ...]


def terrain_swath_interval(
    grid: BathymetryGrid,
    line_x: float,
    y: float,
    opening_degrees: float,
) -> SwathInterval:
    """在指定横截面上求波束与分段线性海底的首次交点。"""
    profile = _depth_profile(grid, y)
    return _swath_interval_on_profile(
        grid.x,
        profile.depths,
        line_x,
        opening_degrees,
    )


def plan_parallel_grid_lines(
    grid: BathymetryGrid,
    opening_degrees: float = 120.0,
    target_minimum_overlap: float = 0.10,
    scan_step: float | None = None,
    position_tolerance: float = 0.01,
    max_lines: int = 1000,
    first_line_x: float | None = None,
) -> GridLinePlan:
    """生成贯穿南北边界的保守平行测线基线。

    每次选择仍能使全部审计横截面达到目标重叠率的最远东侧位置。
    审计横截面同时包含原始网格行和相邻行中点。
    """
    _validate_opening(opening_degrees)
    if not 0 <= target_minimum_overlap < 1:
        raise ValueError("target_minimum_overlap 必须位于 [0, 1)。")
    if position_tolerance <= 0:
        raise ValueError("position_tolerance 必须大于 0。")
    if max_lines <= 0:
        raise ValueError("max_lines 必须大于 0。")

    minimum_dx = min(
        right - left for left, right in zip(grid.x, grid.x[1:])
    )
    step = minimum_dx / 2 if scan_step is None else scan_step
    if step <= 0:
        raise ValueError("scan_step 必须大于 0。")

    audit_y = _audit_y_coordinates(grid)
    profiles = tuple(_depth_profile(grid, y) for y in audit_y)
    interval_cache: dict[float, tuple[SwathInterval, ...]] = {}

    def intervals(line_x: float) -> tuple[SwathInterval, ...]:
        key = round(line_x, 9)
        if key not in interval_cache:
            interval_cache[key] = tuple(
                _swath_interval_on_profile(
                    grid.x,
                    profile.depths,
                    line_x,
                    opening_degrees,
                )
                for profile in profiles
            )
        return interval_cache[key]

    west = grid.x[0]
    east = grid.x[-1]

    first_x = west if first_line_x is None else first_line_x
    if not west <= first_x <= east:
        raise ValueError("first_line_x 必须位于网格横向范围内。")
    if any(
        interval.left > west + _EPSILON for interval in intervals(first_x)
    ):
        raise ValueError("first_line_x 的西侧波束不能覆盖西边界。")
    line_positions = [first_x]

    for _ in range(max_lines):
        current_x = line_positions[-1]
        current_intervals = intervals(current_x)
        if all(
            interval.right >= east - _EPSILON
            for interval in current_intervals
        ):
            lines = tuple(
                GridSurveyLine(
                    x=position,
                    y_start=grid.y[0],
                    y_stop=grid.y[-1],
                )
                for position in line_positions
            )
            return GridLinePlan(
                opening_degrees=opening_degrees,
                target_minimum_overlap=target_minimum_overlap,
                lines=lines,
            )

        def overlap_is_valid(candidate_x: float) -> bool:
            candidate_intervals = intervals(candidate_x)
            return all(
                _directional_interval_overlap(
                    previous,
                    current,
                    previous_x=current_x,
                    current_x=candidate_x,
                )
                >= target_minimum_overlap - _EPSILON
                for previous, current in zip(
                    current_intervals,
                    candidate_intervals,
                )
            )

        next_x = _farthest_valid_position(
            start=current_x,
            stop=east,
            step=step,
            tolerance=position_tolerance,
            predicate=overlap_is_valid,
        )
        if next_x <= current_x + position_tolerance:
            raise RuntimeError("测线递推未向东侧推进。")
        line_positions.append(next_x)

    raise RuntimeError("测线递推超过 max_lines，仍未覆盖东侧边界。")


def plan_banded_grid_lines(
    grid: BathymetryGrid,
    band_height_cells: int = 25,
    opening_degrees: float = 120.0,
    target_minimum_overlap: float = 0.10,
    scan_step: float | None = None,
    position_tolerance: float = 0.01,
    max_lines_per_band: int = 1000,
    phase_candidate_count: int = 5,
) -> GridLinePlan:
    """将海域按东西向边界分带，并在每带内独立生成南北向测线。"""
    if band_height_cells <= 0:
        raise ValueError("band_height_cells 必须大于 0。")
    if phase_candidate_count <= 0:
        raise ValueError("phase_candidate_count 必须大于 0。")

    lines: list[GridSurveyLine] = []
    band_count = 0
    cell_count = len(grid.y) - 1
    for row_start in range(0, cell_count, band_height_cells):
        row_stop = min(row_start + band_height_cells, cell_count)
        subgrid = BathymetryGrid(
            x=grid.x,
            y=grid.y[row_start : row_stop + 1],
            depths=grid.depths[row_start : row_stop + 1],
        )
        maximum_first_x = _maximum_west_covering_position(
            subgrid,
            opening_degrees=opening_degrees,
            scan_step=scan_step,
            position_tolerance=position_tolerance,
        )
        if phase_candidate_count == 1:
            first_positions = (grid.x[0],)
        else:
            first_positions = tuple(
                grid.x[0]
                + (maximum_first_x - grid.x[0])
                * index
                / (phase_candidate_count - 1)
                for index in range(phase_candidate_count)
            )
        candidates: list[tuple[tuple[float, ...], GridLinePlan]] = []
        for first_x in first_positions:
            candidate = plan_parallel_grid_lines(
                subgrid,
                opening_degrees=opening_degrees,
                target_minimum_overlap=target_minimum_overlap,
                scan_step=scan_step,
                position_tolerance=position_tolerance,
                max_lines=max_lines_per_band,
                first_line_x=first_x,
            )
            metrics = evaluate_grid_plan(subgrid, candidate)
            objective = (
                float(len(candidate.lines)),
                metrics.overlap_above_limit_length,
                metrics.maximum_overlap,
            )
            candidates.append((objective, candidate))
        _, band_plan = min(candidates, key=lambda item: item[0])
        lines.extend(band_plan.lines)
        band_count += 1

    return GridLinePlan(
        opening_degrees=opening_degrees,
        target_minimum_overlap=target_minimum_overlap,
        lines=tuple(lines),
        planning_method="fixed-y-bands",
        band_count=band_count,
    )


def evaluate_grid_plan(
    grid: BathymetryGrid,
    plan: GridLinePlan,
    excessive_overlap_limit: float = 0.20,
) -> GridPlanMetrics:
    """在原始网格单元中点复算覆盖面积和相邻线重叠长度。"""
    if not plan.lines:
        raise ValueError("plan 至少需要一条测线。")
    _validate_opening(plan.opening_degrees)
    if not 0 <= excessive_overlap_limit < 1:
        raise ValueError("excessive_overlap_limit 必须位于 [0, 1)。")
    if any(
        line.y_start < grid.y[0]
        or line.y_stop > grid.y[-1]
        or line.y_stop <= line.y_start
        for line in plan.lines
    ):
        raise ValueError("测线纵向范围必须位于网格内且长度为正。")

    west = grid.x[0]
    east = grid.x[-1]
    total_area = (east - west) * (grid.y[-1] - grid.y[0])
    uncovered_area = 0.0
    excessive_length = 0.0
    overlap_values: list[float] = []

    for lower_y, upper_y in zip(grid.y, grid.y[1:]):
        y = (lower_y + upper_y) / 2
        height = upper_y - lower_y
        profile = _depth_profile(grid, y)
        active_lines = tuple(
            sorted(
                (
                    line
                    for line in plan.lines
                    if line.y_start - _EPSILON
                    <= y
                    <= line.y_stop + _EPSILON
                ),
                key=lambda line: line.x,
            )
        )
        if not active_lines:
            uncovered_area += (east - west) * height
            continue
        if any(
            right.x <= left.x
            for left, right in zip(active_lines, active_lines[1:])
        ):
            raise ValueError("同一分带内的测线必须按 x 坐标严格递增。")
        intervals = tuple(
            _swath_interval_on_profile(
                grid.x,
                profile.depths,
                line.x,
                plan.opening_degrees,
            )
            for line in active_lines
        )
        uncovered_width = _uncovered_width(intervals, west, east)
        uncovered_area += uncovered_width * height

        for index, (previous, current) in enumerate(
            zip(intervals, intervals[1:])
        ):
            overlap = _directional_interval_overlap(
                previous,
                current,
                previous_x=active_lines[index].x,
                current_x=active_lines[index + 1].x,
            )
            overlap_values.append(overlap)
            if overlap > excessive_overlap_limit + _EPSILON:
                excessive_length += height

    return GridPlanMetrics(
        total_length=plan.total_length,
        uncovered_area=uncovered_area,
        uncovered_area_percentage=100 * uncovered_area / total_area,
        overlap_above_limit_length=excessive_length,
        minimum_overlap=min(overlap_values) if overlap_values else 1.0,
        maximum_overlap=max(overlap_values) if overlap_values else 1.0,
        evaluation_cell_count=(len(grid.x) - 1) * (len(grid.y) - 1),
    )


def _audit_y_coordinates(grid: BathymetryGrid) -> tuple[float, ...]:
    values = list(grid.y)
    values.extend(
        (lower + upper) / 2 for lower, upper in zip(grid.y, grid.y[1:])
    )
    return tuple(sorted(values))


def _maximum_west_covering_position(
    grid: BathymetryGrid,
    opening_degrees: float,
    scan_step: float | None,
    position_tolerance: float,
) -> float:
    minimum_dx = min(
        right - left for left, right in zip(grid.x, grid.x[1:])
    )
    step = minimum_dx / 2 if scan_step is None else scan_step
    profiles = tuple(
        _depth_profile(grid, y) for y in _audit_y_coordinates(grid)
    )
    west = grid.x[0]

    def covers_west(line_x: float) -> bool:
        return all(
            _swath_interval_on_profile(
                grid.x,
                profile.depths,
                line_x,
                opening_degrees,
            ).left
            <= west + _EPSILON
            for profile in profiles
        )

    return _farthest_valid_position(
        start=west,
        stop=grid.x[-1],
        step=step,
        tolerance=position_tolerance,
        predicate=covers_west,
    )


def _depth_profile(grid: BathymetryGrid, y: float) -> _DepthProfile:
    if not grid.y[0] <= y <= grid.y[-1]:
        raise ValueError("y 位于网格范围之外。")
    row = min(max(bisect_right(grid.y, y) - 1, 0), len(grid.y) - 2)
    lower_y = grid.y[row]
    upper_y = grid.y[row + 1]
    fraction = (y - lower_y) / (upper_y - lower_y)
    depths = tuple(
        lower * (1 - fraction) + upper * fraction
        for lower, upper in zip(
            grid.depths[row],
            grid.depths[row + 1],
        )
    )
    return _DepthProfile(y=y, depths=depths)


def _swath_interval_on_profile(
    x_coordinates: Sequence[float],
    depths: Sequence[float],
    line_x: float,
    opening_degrees: float,
) -> SwathInterval:
    _validate_opening(opening_degrees)
    if len(x_coordinates) != len(depths) or len(x_coordinates) < 2:
        raise ValueError("横坐标与水深剖面长度必须一致且至少为 2。")
    if not x_coordinates[0] <= line_x <= x_coordinates[-1]:
        raise ValueError("line_x 位于网格范围之外。")
    if any(not isfinite(depth) or depth <= 0 for depth in depths):
        raise ValueError("剖面水深必须是有限正数。")

    beam_tangent = tan(radians(opening_degrees / 2))
    left = _first_beam_intersection(
        x_coordinates,
        depths,
        line_x,
        direction=-1,
        beam_tangent=beam_tangent,
    )
    right = _first_beam_intersection(
        x_coordinates,
        depths,
        line_x,
        direction=1,
        beam_tangent=beam_tangent,
    )
    return SwathInterval(left=left, right=right)


def _first_beam_intersection(
    x_coordinates: Sequence[float],
    depths: Sequence[float],
    line_x: float,
    direction: int,
    beam_tangent: float,
) -> float:
    line_depth = _linear_value(x_coordinates, depths, line_x)
    if line_depth <= 0:
        raise ValueError("测线位置水深必须大于 0。")

    if direction == 1:
        boundary_points = [
            value for value in x_coordinates if value > line_x + _EPSILON
        ]
    elif direction == -1:
        boundary_points = [
            value for value in reversed(x_coordinates)
            if value < line_x - _EPSILON
        ]
    else:
        raise ValueError("direction 必须为 -1 或 1。")

    previous_x = line_x
    previous_value = -line_depth
    for current_x in boundary_points:
        current_depth = _linear_value(
            x_coordinates,
            depths,
            current_x,
        )
        beam_depth = abs(current_x - line_x) / beam_tangent
        current_value = beam_depth - current_depth
        if current_value >= 0:
            fraction = -previous_value / (
                current_value - previous_value
            )
            return previous_x + fraction * (current_x - previous_x)
        previous_x = current_x
        previous_value = current_value

    return x_coordinates[-1] if direction == 1 else x_coordinates[0]


def _linear_value(
    coordinates: Sequence[float],
    values: Sequence[float],
    coordinate: float,
) -> float:
    index = min(
        max(bisect_right(coordinates, coordinate) - 1, 0),
        len(coordinates) - 2,
    )
    left = coordinates[index]
    right = coordinates[index + 1]
    fraction = (coordinate - left) / (right - left)
    return values[index] * (1 - fraction) + values[index + 1] * fraction


def _directional_interval_overlap(
    previous: SwathInterval,
    current: SwathInterval,
    previous_x: float,
    current_x: float,
) -> float:
    facing_width = (
        previous.right
        - previous_x
        + current_x
        - current.left
    )
    if facing_width <= _EPSILON:
        raise ValueError("相向覆盖宽度必须大于 0。")
    signed_overlap = previous.right - current.left
    return signed_overlap / facing_width


def _uncovered_width(
    intervals: Iterable[SwathInterval],
    west: float,
    east: float,
) -> float:
    clipped = sorted(
        (
            max(west, interval.left),
            min(east, interval.right),
        )
        for interval in intervals
        if interval.right > west and interval.left < east
    )
    if not clipped:
        return east - west

    covered = 0.0
    current_left, current_right = clipped[0]
    for left, right in clipped[1:]:
        if left <= current_right:
            current_right = max(current_right, right)
        else:
            covered += current_right - current_left
            current_left, current_right = left, right
    covered += current_right - current_left
    return max(0.0, east - west - covered)


def _farthest_valid_position(
    start: float,
    stop: float,
    step: float,
    tolerance: float,
    predicate,
) -> float:
    if not predicate(start):
        raise RuntimeError("起始位置不满足布线约束。")
    valid = start
    candidate = min(start + step, stop)
    while candidate <= stop + _EPSILON and predicate(candidate):
        valid = candidate
        if candidate >= stop - _EPSILON:
            return stop
        candidate = min(candidate + step, stop)

    invalid = candidate
    while invalid - valid > tolerance:
        middle = (valid + invalid) / 2
        if predicate(middle):
            valid = middle
        else:
            invalid = middle
    return valid


def _validate_opening(opening_degrees: float) -> None:
    if not 0 < opening_degrees < 180:
        raise ValueError("opening_degrees 必须位于 (0, 180)。")

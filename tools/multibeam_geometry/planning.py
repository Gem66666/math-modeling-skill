from __future__ import annotations

from dataclasses import dataclass
from math import cos, radians, sin, tan

from tools.multibeam_geometry.geometry import (
    CoverageWidths,
    coverage_widths,
    directional_overlap_rate,
)


_EPSILON = 1e-9


@dataclass(frozen=True)
class SurveyLine:
    """规则坡面内一条平行等深线测线的横向信息。"""

    position: float
    depth: float
    coverage: CoverageWidths
    left_edge: float
    right_edge: float


@dataclass(frozen=True)
class ParallelLinePlan:
    """平行等深线基线方案。"""

    cross_track_width: float
    along_track_length: float
    target_overlap: float
    lines: tuple[SurveyLine, ...]

    @property
    def total_length(self) -> float:
        return len(self.lines) * self.along_track_length


@dataclass(frozen=True)
class PlanValidation:
    """覆盖与重叠约束的复算结果。"""

    overlap_rates: tuple[float, ...]
    west_gap: float
    east_gap: float
    internal_gap_total: float
    fully_covered: bool
    overlap_within_bounds: bool


def _line_at_position(
    position: float,
    west_depth: float,
    slope_degrees: float,
    opening_degrees: float,
) -> SurveyLine:
    alpha = radians(slope_degrees)
    depth = west_depth - position * tan(alpha)
    coverage = coverage_widths(
        depth,
        slope_degrees,
        opening_degrees,
    )
    left_edge = position - coverage.left * cos(alpha)
    right_edge = position + coverage.right * cos(alpha)
    return SurveyLine(
        position=position,
        depth=depth,
        coverage=coverage,
        left_edge=left_edge,
        right_edge=right_edge,
    )


def plan_parallel_contour_lines(
    cross_track_width: float,
    along_track_length: float,
    center_depth: float,
    slope_degrees: float,
    opening_degrees: float,
    target_overlap: float = 0.10,
    max_lines: int = 10_000,
) -> ParallelLinePlan:
    """从深水侧向浅水侧生成平行等深线基线方案。"""
    if cross_track_width <= 0 or along_track_length <= 0:
        raise ValueError("海域宽度和测线长度必须大于 0。")
    if center_depth <= 0:
        raise ValueError("center_depth 必须大于 0。")
    if not 0.10 <= target_overlap <= 0.20:
        raise ValueError("target_overlap 必须位于 [0.10, 0.20]。")
    if max_lines <= 0:
        raise ValueError("max_lines 必须大于 0。")

    alpha = radians(slope_degrees)
    gamma = radians(opening_degrees / 2)
    west_depth = center_depth + cross_track_width * tan(alpha) / 2
    east_depth = west_depth - cross_track_width * tan(alpha)
    if west_depth <= 0 or east_depth <= 0:
        raise ValueError("整个海域内的水深必须保持为正。")

    first_position = west_depth * tan(gamma)
    if first_position < 0 or first_position > cross_track_width:
        raise ValueError("第一条测线位置不在海域横向范围内。")

    left_factor = sin(gamma) / cos(gamma + alpha)
    right_factor = sin(gamma) / cos(gamma - alpha)
    projection = cos(alpha)
    depth_gradient = tan(alpha)
    spacing_fraction = 1 - target_overlap

    lines: list[SurveyLine] = []
    current = _line_at_position(
        first_position,
        west_depth,
        slope_degrees,
        opening_degrees,
    )

    for _ in range(max_lines):
        lines.append(current)
        if current.right_edge >= cross_track_width - _EPSILON:
            return ParallelLinePlan(
                cross_track_width=cross_track_width,
                along_track_length=along_track_length,
                target_overlap=target_overlap,
                lines=tuple(lines),
            )

        numerator = current.position + spacing_fraction * projection * (
            current.coverage.right + left_factor * west_depth
        )
        denominator = 1 + (
            spacing_fraction
            * projection
            * left_factor
            * depth_gradient
        )
        next_position = numerator / denominator

        if next_position <= current.position + _EPSILON:
            raise RuntimeError("测线递推未向浅水侧推进。")

        current = _line_at_position(
            next_position,
            west_depth,
            slope_degrees,
            opening_degrees,
        )

    raise RuntimeError("测线递推超过 max_lines，未覆盖浅水边界。")


def validate_parallel_plan(
    plan: ParallelLinePlan,
    slope_degrees: float,
    minimum_overlap: float = 0.10,
    maximum_overlap: float = 0.20,
    tolerance: float = 1e-8,
) -> PlanValidation:
    """根据实际边缘和方向性口径复算覆盖与重叠约束。"""
    if not plan.lines:
        raise ValueError("plan 至少需要一条测线。")

    overlap_rates = tuple(
        directional_overlap_rate(
            previous.coverage,
            current.coverage,
            current.position - previous.position,
            slope_degrees,
        )
        for previous, current in zip(plan.lines, plan.lines[1:])
    )
    internal_gap_total = sum(
        max(0.0, current.left_edge - previous.right_edge)
        for previous, current in zip(plan.lines, plan.lines[1:])
    )
    west_gap = max(0.0, plan.lines[0].left_edge)
    east_gap = max(
        0.0,
        plan.cross_track_width - plan.lines[-1].right_edge,
    )
    fully_covered = (
        west_gap <= tolerance
        and east_gap <= tolerance
        and internal_gap_total <= tolerance
    )
    overlap_within_bounds = all(
        minimum_overlap - tolerance
        <= rate
        <= maximum_overlap + tolerance
        for rate in overlap_rates
    )
    return PlanValidation(
        overlap_rates=overlap_rates,
        west_gap=west_gap,
        east_gap=east_gap,
        internal_gap_total=internal_gap_total,
        fully_covered=fully_covered,
        overlap_within_bounds=overlap_within_bounds,
    )

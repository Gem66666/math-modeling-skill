from __future__ import annotations

from dataclasses import dataclass
from math import atan, cos, degrees, radians, sin, tan


_EPSILON = 1e-12


@dataclass(frozen=True)
class CoverageWidths:
    """坡面坐标中的左宽、右宽和总宽。"""

    left: float
    right: float
    total: float


@dataclass(frozen=True)
class SwathInterval:
    """同一坡面坐标轴上的条带闭区间。"""

    left: float
    right: float

    @property
    def width(self) -> float:
        return self.right - self.left


@dataclass(frozen=True)
class DirectionalSlopes:
    """沿测线与垂直测线方向的有符号坡度角，单位为度。"""

    along: float
    cross: float


def coverage_widths(
    depth: float,
    slope_degrees: float,
    opening_degrees: float,
) -> CoverageWidths:
    """计算倾斜海底上的左右坡面覆盖宽度。

    坐标约定：海底向右上升时坡度为正；opening_degrees 是全开角。
    """
    if depth <= 0:
        raise ValueError("depth 必须大于 0。")
    if not 0 < opening_degrees < 180:
        raise ValueError("opening_degrees 必须位于 (0, 180)。")

    alpha = radians(slope_degrees)
    gamma = radians(opening_degrees / 2)
    left_denominator = cos(gamma + alpha)
    right_denominator = cos(gamma - alpha)

    if left_denominator <= _EPSILON or right_denominator <= _EPSILON:
        raise ValueError("波束与坡面几何无效：分母余弦必须为正。")

    left = depth * sin(gamma) / left_denominator
    right = depth * sin(gamma) / right_denominator
    return CoverageWidths(left=left, right=right, total=left + right)


def depth_at_horizontal_offset(
    center_depth: float,
    horizontal_offset: float,
    slope_degrees: float,
) -> float:
    """计算相对中心点水平偏移后的垂直水深。

    正偏移指向上坡方向，因此正坡度下水深随偏移增加而减小。
    """
    depth = center_depth - horizontal_offset * tan(radians(slope_degrees))
    if depth <= 0:
        raise ValueError("计算得到的水深必须大于 0。")
    return depth


def directional_slopes(
    plane_slope_degrees: float,
    heading_degrees: float,
) -> DirectionalSlopes:
    """按培训材料坐标分解沿测线与横向坡度。"""
    alpha_tangent = tan(radians(plane_slope_degrees))
    beta = radians(heading_degrees)
    along = degrees(atan(-alpha_tangent * cos(beta)))
    cross = degrees(atan(-alpha_tangent * sin(beta)))
    return DirectionalSlopes(along=along, cross=cross)


def depth_along_heading(
    center_depth: float,
    distance: float,
    plane_slope_degrees: float,
    heading_degrees: float,
) -> float:
    """计算船舶沿给定航向移动后的垂直水深。"""
    if center_depth <= 0:
        raise ValueError("center_depth 必须大于 0。")
    if distance < 0:
        raise ValueError("distance 不能小于 0。")

    depth = center_depth + distance * tan(
        radians(plane_slope_degrees)
    ) * cos(radians(heading_degrees))
    if depth <= 0:
        raise ValueError("计算得到的水深必须大于 0。")
    return depth


def coverage_for_heading(
    center_depth: float,
    distance: float,
    plane_slope_degrees: float,
    heading_degrees: float,
    opening_degrees: float,
) -> CoverageWidths:
    """按航向更新水深，再用横向坡度计算覆盖宽度。"""
    depth = depth_along_heading(
        center_depth,
        distance,
        plane_slope_degrees,
        heading_degrees,
    )
    slopes = directional_slopes(
        plane_slope_degrees,
        heading_degrees,
    )
    return coverage_widths(
        depth,
        slopes.cross,
        opening_degrees,
    )


def directional_overlap_rate(
    previous: CoverageWidths,
    current: CoverageWidths,
    horizontal_spacing: float,
    slope_degrees: float,
) -> float:
    """计算从左侧 previous 到右侧 current 的方向性重叠率。"""
    if horizontal_spacing < 0:
        raise ValueError("horizontal_spacing 不能小于 0。")

    projection = (previous.right + current.left) * cos(
        radians(slope_degrees)
    )
    if projection <= _EPSILON:
        raise ValueError("相向覆盖宽度的水平投影必须大于 0。")
    return 1 - horizontal_spacing / projection


def symmetric_overlap_rate(
    first: CoverageWidths,
    second: CoverageWidths,
    horizontal_spacing: float,
    slope_degrees: float,
) -> float:
    """计算以平均总宽度归一化的对称重叠率。"""
    if horizontal_spacing < 0:
        raise ValueError("horizontal_spacing 不能小于 0。")

    slope_cosine = cos(radians(slope_degrees))
    average_width = (first.total + second.total) / 2
    if slope_cosine <= _EPSILON or average_width <= _EPSILON:
        raise ValueError("坡面投影与平均覆盖宽度必须大于 0。")
    return 1 - (horizontal_spacing / slope_cosine) / average_width


def swath_interval(
    station_along_slope: float,
    widths: CoverageWidths,
) -> SwathInterval:
    """将测线及其左右宽度转换为坡面坐标上的覆盖区间。"""
    return SwathInterval(
        left=station_along_slope - widths.left,
        right=station_along_slope + widths.right,
    )


def signed_interval_overlap_rate(
    first: SwathInterval,
    second: SwathInterval,
) -> float:
    """计算实际区间的有符号交叠率；负值表示漏测缝隙。"""
    if first.width <= _EPSILON or second.width <= _EPSILON:
        raise ValueError("条带区间宽度必须大于 0。")

    signed_overlap = min(first.right, second.right) - max(
        first.left,
        second.left,
    )
    average_width = (first.width + second.width) / 2
    return signed_overlap / average_width

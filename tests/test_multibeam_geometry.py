from __future__ import annotations

import math

import pytest

from tools.multibeam_geometry.geometry import (
    CoverageWidths,
    DirectionalSlopes,
    SwathInterval,
    coverage_for_heading,
    coverage_widths,
    depth_along_heading,
    depth_at_horizontal_offset,
    directional_slopes,
    directional_overlap_rate,
    signed_interval_overlap_rate,
    swath_interval,
    symmetric_overlap_rate,
)


def test_horizontal_seabed_reduces_to_standard_width() -> None:
    widths = coverage_widths(
        depth=70,
        slope_degrees=0,
        opening_degrees=120,
    )
    half_width = 70 * math.tan(math.radians(60))

    assert widths.left == pytest.approx(half_width)
    assert widths.right == pytest.approx(half_width)
    assert widths.total == pytest.approx(2 * half_width)


def test_sloped_widths_sum_to_total() -> None:
    widths = coverage_widths(
        depth=70,
        slope_degrees=1.5,
        opening_degrees=120,
    )

    assert widths.left > widths.right
    assert widths.total == pytest.approx(widths.left + widths.right)
    assert widths.total == pytest.approx(243.0702574623)


def test_depth_profile_matches_training_table() -> None:
    offsets = list(range(-800, 801, 200))
    actual = [
        depth_at_horizontal_offset(70, offset, 1.5)
        for offset in offsets
    ]
    expected = [90.95, 85.71, 80.47, 75.24, 70, 64.76, 59.53, 54.29, 49.05]

    assert [round(value, 2) for value in actual] == expected


def test_training_table_one_regression() -> None:
    offsets = list(range(-800, 801, 200))
    depths = [
        depth_at_horizontal_offset(70, offset, 1.5)
        for offset in offsets
    ]
    widths = [
        coverage_widths(depth, 1.5, 120)
        for depth in depths
    ]
    overlap_rates = [
        directional_overlap_rate(widths[index - 1], widths[index], 200, 1.5)
        for index in range(1, len(widths))
    ]

    expected_widths = [
        315.81,
        297.63,
        279.44,
        261.26,
        243.07,
        224.88,
        206.70,
        188.51,
        170.33,
    ]
    expected_rates = [34.68, 30.56, 25.88, 20.53, 14.34, 7.11, -1.46, -11.77]

    assert [round(item.total, 2) for item in widths] == expected_widths
    assert [round(rate * 100, 2) for rate in overlap_rates] == expected_rates


def test_directional_rate_marks_touch_and_gap() -> None:
    previous = CoverageWidths(left=40, right=50, total=90)
    current = CoverageWidths(left=30, right=45, total=75)
    alpha = 1.5
    touching_spacing = (previous.right + current.left) * math.cos(
        math.radians(alpha)
    )

    touching = directional_overlap_rate(
        previous,
        current,
        touching_spacing,
        alpha,
    )
    gap = directional_overlap_rate(
        previous,
        current,
        touching_spacing + 1,
        alpha,
    )

    assert touching == pytest.approx(0)
    assert gap < 0


def test_symmetric_rate_is_order_independent() -> None:
    first = CoverageWidths(left=40, right=50, total=90)
    second = CoverageWidths(left=30, right=45, total=75)

    forward = symmetric_overlap_rate(first, second, 20, 1.5)
    backward = symmetric_overlap_rate(second, first, 20, 1.5)

    assert forward == pytest.approx(backward)


def test_signed_interval_overlap_invariants() -> None:
    base = SwathInterval(left=-50, right=50)
    same = SwathInterval(left=-50, right=50)
    touching = SwathInterval(left=50, right=150)
    gap = SwathInterval(left=60, right=160)

    assert signed_interval_overlap_rate(base, same) == pytest.approx(1)
    assert signed_interval_overlap_rate(base, touching) == pytest.approx(0)
    assert signed_interval_overlap_rate(base, gap) < 0
    assert signed_interval_overlap_rate(base, gap) == pytest.approx(
        signed_interval_overlap_rate(gap, base)
    )


def test_swath_interval_uses_left_and_right_widths() -> None:
    widths = CoverageWidths(left=30, right=50, total=80)

    interval = swath_interval(100, widths)

    assert interval == SwathInterval(left=70, right=150)


@pytest.mark.parametrize(
    ("heading", "expected"),
    [
        (0, DirectionalSlopes(along=-1.5, cross=0)),
        (90, DirectionalSlopes(along=0, cross=-1.5)),
        (180, DirectionalSlopes(along=1.5, cross=0)),
        (270, DirectionalSlopes(along=0, cross=1.5)),
    ],
)
def test_directional_slopes_at_cardinal_headings(
    heading: float,
    expected: DirectionalSlopes,
) -> None:
    actual = directional_slopes(1.5, heading)

    assert actual.along == pytest.approx(expected.along, abs=1e-12)
    assert actual.cross == pytest.approx(expected.cross, abs=1e-12)


@pytest.mark.parametrize("heading", [0, 30, 45, 90, 135, 225, 315])
def test_directional_slope_components_preserve_gradient(
    heading: float,
) -> None:
    slopes = directional_slopes(1.5, heading)
    component_sum = (
        math.tan(math.radians(slopes.along)) ** 2
        + math.tan(math.radians(slopes.cross)) ** 2
    )

    assert component_sum == pytest.approx(
        math.tan(math.radians(1.5)) ** 2
    )


def test_depth_change_matches_along_slope() -> None:
    distance = 0.3 * 1852
    slopes = directional_slopes(1.5, 45)
    direct = depth_along_heading(120, distance, 1.5, 45)
    via_slope = 120 - distance * math.tan(
        math.radians(slopes.along)
    )

    assert direct == pytest.approx(via_slope)


def test_heading_is_periodic() -> None:
    first = coverage_for_heading(120, 0.9 * 1852, 1.5, 45, 120)
    repeated = coverage_for_heading(120, 0.9 * 1852, 1.5, 405, 120)

    assert repeated == pytest.approx(first)


def test_training_table_two_regression() -> None:
    headings = [0, 45, 90, 135, 180, 225, 270, 315]
    distances = [value * 0.3 * 1852 for value in range(8)]
    expected = [
        [415.69, 466.09, 516.49, 566.89, 617.29, 667.69, 718.09, 768.48],
        [416.19, 451.87, 487.55, 523.23, 558.91, 594.59, 630.27, 665.95],
        [416.69, 416.69, 416.69, 416.69, 416.69, 416.69, 416.69, 416.69],
        [416.19, 380.51, 344.83, 309.15, 273.47, 237.79, 202.11, 166.43],
        [415.69, 365.29, 314.89, 264.50, 214.10, 163.70, 113.30, 62.90],
        [416.19, 380.51, 344.83, 309.15, 273.47, 237.79, 202.11, 166.43],
        [416.69, 416.69, 416.69, 416.69, 416.69, 416.69, 416.69, 416.69],
        [416.19, 451.87, 487.55, 523.23, 558.91, 594.59, 630.27, 665.95],
    ]

    actual = [
        [
            round(
                coverage_for_heading(
                    120,
                    distance,
                    1.5,
                    heading,
                    120,
                ).total,
                2,
            )
            for distance in distances
        ]
        for heading in headings
    ]

    assert actual == expected


@pytest.mark.parametrize(
    ("depth", "slope", "opening"),
    [
        (0, 0, 120),
        (-1, 0, 120),
        (70, 0, 0),
        (70, 0, 180),
        (70, 35, 120),
    ],
)
def test_invalid_geometry_is_rejected(
    depth: float,
    slope: float,
    opening: float,
) -> None:
    with pytest.raises(ValueError):
        coverage_widths(depth, slope, opening)

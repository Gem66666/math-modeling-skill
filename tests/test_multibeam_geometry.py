from __future__ import annotations

import math

import pytest

from tools.multibeam_geometry.geometry import (
    CoverageWidths,
    SwathInterval,
    coverage_widths,
    depth_at_horizontal_offset,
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

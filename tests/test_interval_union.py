from __future__ import annotations

import pytest

from tools.interval_union.intervals import (
    IntervalValidationError,
    merge_intervals,
    summarize_groups,
    union_length,
)


def test_merge_overlapping_touching_and_disjoint_intervals() -> None:
    assert merge_intervals([[0, 2], [1, 3], [3, 4], [6, 7]]) == [
        (0.0, 4.0),
        (6.0, 7.0),
    ]


def test_union_length_does_not_double_count_overlap() -> None:
    assert union_length([[0, 3], [1, 2], [2, 5]]) == pytest.approx(5.0)


def test_tolerance_can_merge_small_numeric_gap() -> None:
    merged = merge_intervals([[0, 1], [1.0000001, 2]], tolerance=1e-6)
    assert merged == [(0.0, 2.0)]


def test_group_summary_reports_unique_contribution_and_redundancy() -> None:
    report = summarize_groups(
        {
            "action-a": [[0, 3]],
            "action-b": [[2, 5]],
            "action-c": [[6, 7]],
        }
    )

    assert report["merged_intervals"] == [[0.0, 5.0], [6.0, 7.0]]
    assert report["total_union_length"] == pytest.approx(6.0)
    assert report["longest_continuous_length"] == pytest.approx(5.0)
    assert report["standalone_length"] == {
        "action-a": 3.0,
        "action-b": 3.0,
        "action-c": 1.0,
    }
    assert report["unique_contribution"] == {
        "action-a": 2.0,
        "action-b": 2.0,
        "action-c": 1.0,
    }
    assert report["overlap_redundancy"] == pytest.approx(1.0)


def test_zero_length_intervals_are_ignored() -> None:
    assert merge_intervals([[1, 1], [2, 3]]) == [(2.0, 3.0)]


@pytest.mark.parametrize(
    "intervals",
    (
        [[2, 1]],
        [["0", 1]],
        [[0, float("inf")]],
        [[0, 1, 2]],
    ),
)
def test_invalid_intervals_are_rejected(intervals: list[list[object]]) -> None:
    with pytest.raises(IntervalValidationError):
        merge_intervals(intervals)


def test_negative_tolerance_is_rejected() -> None:
    with pytest.raises(IntervalValidationError, match="tolerance"):
        merge_intervals([[0, 1]], tolerance=-0.1)

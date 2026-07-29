from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any, Iterable


class IntervalValidationError(ValueError):
    """Raised when an interval input is malformed."""


Interval = tuple[float, float]


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise IntervalValidationError(f"{field} 必须是有限数值。")
    result = float(value)
    if not math.isfinite(result):
        raise IntervalValidationError(f"{field} 必须是有限数值。")
    return result


def normalize_intervals(raw_intervals: Iterable[Any]) -> list[Interval]:
    """Validate intervals, discard zero-length entries, and sort them."""
    normalized: list[Interval] = []
    for index, raw in enumerate(raw_intervals):
        if not isinstance(raw, (list, tuple)) or len(raw) != 2:
            raise IntervalValidationError(
                f"intervals[{index}] 必须是包含起点和终点的二元数组。"
            )
        start = _number(raw[0], f"intervals[{index}][0]")
        end = _number(raw[1], f"intervals[{index}][1]")
        if end < start:
            raise IntervalValidationError(
                f"intervals[{index}] 的终点不能早于起点。"
            )
        if end > start:
            normalized.append((start, end))
    return sorted(normalized)


def merge_intervals(
    raw_intervals: Iterable[Any],
    *,
    tolerance: float = 0.0,
) -> list[Interval]:
    """Merge overlapping or nearly touching intervals."""
    tolerance = _number(tolerance, "tolerance")
    if tolerance < 0:
        raise IntervalValidationError("tolerance 不能小于 0。")

    intervals = normalize_intervals(raw_intervals)
    if not intervals:
        return []

    merged = [intervals[0]]
    for start, end in intervals[1:]:
        current_start, current_end = merged[-1]
        if start <= current_end + tolerance:
            merged[-1] = (current_start, max(current_end, end))
        else:
            merged.append((start, end))
    return merged


def union_length(
    raw_intervals: Iterable[Any],
    *,
    tolerance: float = 0.0,
) -> float:
    """Return the measure of an interval union."""
    return sum(
        end - start
        for start, end in merge_intervals(raw_intervals, tolerance=tolerance)
    )


def summarize_groups(
    groups: dict[str, Any],
    *,
    tolerance: float = 0.0,
) -> dict[str, Any]:
    """Summarize union length, overlap, and each group's unique contribution."""
    if not isinstance(groups, dict):
        raise IntervalValidationError("groups 必须是对象。")

    normalized_groups: dict[str, list[Interval]] = {}
    for name, intervals in groups.items():
        if not isinstance(name, str) or not name.strip():
            raise IntervalValidationError("groups 的键必须是非空字符串。")
        if not isinstance(intervals, list):
            raise IntervalValidationError(f"groups.{name} 必须是区间数组。")
        normalized_groups[name] = normalize_intervals(intervals)

    all_intervals = [
        interval
        for intervals in normalized_groups.values()
        for interval in intervals
    ]
    merged = merge_intervals(all_intervals, tolerance=tolerance)
    total = sum(end - start for start, end in merged)

    standalone = {
        name: union_length(intervals, tolerance=tolerance)
        for name, intervals in normalized_groups.items()
    }
    unique_contribution: dict[str, float] = {}
    for omitted_name in normalized_groups:
        intervals_without_group = [
            interval
            for name, intervals in normalized_groups.items()
            if name != omitted_name
            for interval in intervals
        ]
        without_length = union_length(
            intervals_without_group,
            tolerance=tolerance,
        )
        unique_contribution[omitted_name] = total - without_length

    return {
        "merged_intervals": [[start, end] for start, end in merged],
        "total_union_length": total,
        "longest_continuous_length": max(
            (end - start for start, end in merged),
            default=0.0,
        ),
        "standalone_length": standalone,
        "unique_contribution": unique_contribution,
        "overlap_redundancy": sum(standalone.values()) - total,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="合并多个动作的有效时间区间并计算唯一贡献与重叠冗余。"
    )
    parser.add_argument("input", type=Path, help="包含 groups 对象的 JSON 文件。")
    parser.add_argument("--output", type=Path, help="可选的 JSON 报告路径。")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise IntervalValidationError("输入 JSON 顶层必须是对象。")
    tolerance = data.get("tolerance", 0.0)
    report = summarize_groups(data.get("groups"), tolerance=tolerance)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"区间报告已保存：{args.output}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()

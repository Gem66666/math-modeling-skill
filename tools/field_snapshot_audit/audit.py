from __future__ import annotations

import argparse
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


TIME_PATTERN = re.compile(
    r"The\s+time\s+is\s+"
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)",
    re.IGNORECASE,
)


class SnapshotAuditError(ValueError):
    """Raised when a field snapshot file cannot be interpreted."""


@dataclass
class SnapshotBlock:
    time: float
    coordinates: set[tuple[float, float]] = field(default_factory=set)
    duplicate_coordinates: int = 0
    malformed_rows: int = 0
    values: list[float] = field(default_factory=list)

    def add_row(self, x: float, y: float, value: float) -> None:
        coordinate = (x, y)
        if coordinate in self.coordinates:
            self.duplicate_coordinates += 1
        self.coordinates.add(coordinate)
        self.values.append(value)


def _parse_numeric_row(line: str) -> tuple[float, float, float] | None:
    parts = line.split()
    if len(parts) != 3:
        return None
    try:
        return tuple(float(part) for part in parts)  # type: ignore[return-value]
    except ValueError:
        return None


def parse_snapshot_text(text: str) -> list[SnapshotBlock]:
    """Parse blocks introduced by 'The time is ...' markers."""
    blocks: list[SnapshotBlock] = []
    current: SnapshotBlock | None = None

    for line in text.splitlines():
        time_match = TIME_PATTERN.search(line)
        if time_match:
            current = SnapshotBlock(time=float(time_match.group(1)))
            blocks.append(current)
            continue

        stripped = line.strip()
        if not stripped or current is None:
            continue

        parsed = _parse_numeric_row(stripped)
        if parsed is None:
            current.malformed_rows += 1
            continue
        current.add_row(*parsed)

    if not blocks:
        raise SnapshotAuditError("未找到 'The time is ...' 时间块。")
    return blocks


def read_snapshot_file(path: Path) -> str:
    """Read common UTF-8/GB18030 text exports without hiding decode failures."""
    raw = path.read_bytes()
    for encoding in ("utf-8-sig", "gb18030"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise SnapshotAuditError(f"无法按 UTF-8 或 GB18030 解码：{path}")


def _block_summary(block: SnapshotBlock) -> dict[str, Any]:
    finite_values = [value for value in block.values if math.isfinite(value)]
    return {
        "time": block.time,
        "row_count": len(block.values),
        "unique_coordinate_count": len(block.coordinates),
        "duplicate_coordinate_count": block.duplicate_coordinates,
        "malformed_row_count": block.malformed_rows,
        "nonfinite_value_count": len(block.values) - len(finite_values),
        "negative_value_count": sum(value < 0 for value in finite_values),
        "nonzero_value_count": sum(value != 0 for value in finite_values),
        "minimum": min(finite_values) if finite_values else None,
        "maximum": max(finite_values) if finite_values else None,
        "sum": math.fsum(finite_values) if finite_values else None,
    }


def audit_blocks(
    blocks: list[SnapshotBlock],
    *,
    expected_step: float | None = None,
    require_nonnegative: bool = False,
    tolerance: float = 1e-9,
) -> dict[str, Any]:
    """Audit time order, grid consistency, numeric values, and optional cadence."""
    if expected_step is not None and expected_step <= 0:
        raise SnapshotAuditError("expected_step 必须大于 0。")

    violations: list[dict[str, Any]] = []
    times = [block.time for block in blocks]

    for index, (previous, current) in enumerate(zip(times, times[1:]), start=1):
        if current < previous - tolerance:
            violations.append(
                {
                    "type": "non_monotonic_time",
                    "block_index": index,
                    "previous_time": previous,
                    "current_time": current,
                }
            )
        elif math.isclose(current, previous, abs_tol=tolerance):
            violations.append(
                {
                    "type": "duplicate_time",
                    "block_index": index,
                    "time": current,
                }
            )

    reference_grid = blocks[0].coordinates
    summaries = []
    for index, block in enumerate(blocks):
        summary = _block_summary(block)
        summaries.append(summary)

        if block.coordinates != reference_grid:
            violations.append(
                {
                    "type": "inconsistent_grid",
                    "block_index": index,
                    "time": block.time,
                    "missing_coordinate_count": len(
                        reference_grid - block.coordinates
                    ),
                    "extra_coordinate_count": len(
                        block.coordinates - reference_grid
                    ),
                }
            )
        if block.duplicate_coordinates:
            violations.append(
                {
                    "type": "duplicate_coordinate",
                    "block_index": index,
                    "time": block.time,
                    "count": block.duplicate_coordinates,
                }
            )
        if block.malformed_rows:
            violations.append(
                {
                    "type": "malformed_row",
                    "block_index": index,
                    "time": block.time,
                    "count": block.malformed_rows,
                }
            )
        if summary["nonfinite_value_count"]:
            violations.append(
                {
                    "type": "nonfinite_value",
                    "block_index": index,
                    "time": block.time,
                    "count": summary["nonfinite_value_count"],
                }
            )
        if require_nonnegative and summary["negative_value_count"]:
            violations.append(
                {
                    "type": "negative_value",
                    "block_index": index,
                    "time": block.time,
                    "count": summary["negative_value_count"],
                }
            )

    deltas = [current - previous for previous, current in zip(times, times[1:])]
    unique_deltas = sorted(
        {
            round(delta, 12)
            for delta in deltas
            if delta > tolerance
        }
    )

    missing_expected_times: list[float] = []
    if expected_step is not None and times:
        cursor = times[0]
        final_time = times[-1]
        observed = set(times)
        while cursor <= final_time + tolerance:
            if not any(
                math.isclose(cursor, value, abs_tol=tolerance)
                for value in observed
            ):
                missing_expected_times.append(cursor)
            cursor += expected_step
        if missing_expected_times:
            violations.append(
                {
                    "type": "missing_expected_time",
                    "count": len(missing_expected_times),
                    "times": missing_expected_times,
                }
            )

    x_values = sorted({coordinate[0] for coordinate in reference_grid})
    y_values = sorted({coordinate[1] for coordinate in reference_grid})

    return {
        "valid": not violations,
        "block_count": len(blocks),
        "first_time": times[0],
        "last_time": times[-1],
        "time_deltas": unique_deltas,
        "missing_expected_times": missing_expected_times,
        "reference_grid": {
            "row_count": len(reference_grid),
            "x_count": len(x_values),
            "y_count": len(y_values),
            "x_range": [x_values[0], x_values[-1]] if x_values else None,
            "y_range": [y_values[0], y_values[-1]] if y_values else None,
        },
        "block_summaries": summaries,
        "violations": violations,
    }


def audit_snapshot_file(
    path: Path,
    *,
    expected_step: float | None = None,
    require_nonnegative: bool = False,
) -> dict[str, Any]:
    blocks = parse_snapshot_text(read_snapshot_file(path))
    return {
        "file": str(path),
        **audit_blocks(
            blocks,
            expected_step=expected_step,
            require_nonnegative=require_nonnegative,
        ),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="审计二维场快照文本的时间块、网格和数值完整性。"
    )
    parser.add_argument("snapshot", type=Path, help="待审计的 .dat 或文本文件。")
    parser.add_argument(
        "--expected-step",
        type=float,
        help="可选的期望时间间隔；提供后检查缺失快照。",
    )
    parser.add_argument(
        "--require-nonnegative",
        action="store_true",
        help="把负值视为违规；仅在状态按机理必须非负时使用。",
    )
    parser.add_argument("--output", type=Path, help="可选的 JSON 报告路径。")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = audit_snapshot_file(
        args.snapshot,
        expected_step=args.expected_step,
        require_nonnegative=args.require_nonnegative,
    )
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"审计报告已保存：{args.output}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()

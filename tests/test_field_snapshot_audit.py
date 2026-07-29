from pathlib import Path

from tools.field_snapshot_audit.audit import audit_snapshot_file


def write_snapshot(path: Path, blocks: list[tuple[float, list[str]]]) -> None:
    lines = ["示例二维场快照"]
    for time, rows in blocks:
        lines.append(f"The time is {time} s")
        lines.extend(rows)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def regular_grid(value: float) -> list[str]:
    return [
        f"0 0 {value}",
        f"0 1 {value + 1}",
        f"1 0 {value + 2}",
        f"1 1 {value + 3}",
    ]


def test_regular_snapshot_file_passes(tmp_path: Path) -> None:
    path = tmp_path / "regular.dat"
    write_snapshot(
        path,
        [
            (0, regular_grid(0)),
            (60, regular_grid(1)),
            (120, regular_grid(2)),
        ],
    )

    report = audit_snapshot_file(
        path,
        expected_step=60,
        require_nonnegative=True,
    )

    assert report["valid"] is True
    assert report["block_count"] == 3
    assert report["time_deltas"] == [60.0]
    assert report["reference_grid"]["row_count"] == 4
    assert report["reference_grid"]["x_count"] == 2
    assert report["reference_grid"]["y_count"] == 2


def test_missing_time_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "missing.dat"
    write_snapshot(
        path,
        [
            (0, regular_grid(0)),
            (120, regular_grid(1)),
        ],
    )

    report = audit_snapshot_file(path, expected_step=60)

    assert report["valid"] is False
    assert report["missing_expected_times"] == [60.0]
    assert any(
        item["type"] == "missing_expected_time"
        for item in report["violations"]
    )


def test_grid_change_and_duplicate_coordinate_are_rejected(
    tmp_path: Path,
) -> None:
    path = tmp_path / "bad-grid.dat"
    write_snapshot(
        path,
        [
            (0, regular_grid(0)),
            (
                60,
                [
                    "0 0 1",
                    "0 0 2",
                    "0 1 3",
                    "2 2 4",
                ],
            ),
        ],
    )

    report = audit_snapshot_file(path)
    violation_types = {item["type"] for item in report["violations"]}

    assert report["valid"] is False
    assert "inconsistent_grid" in violation_types
    assert "duplicate_coordinate" in violation_types


def test_negative_and_nonfinite_values_are_rejected_when_required(
    tmp_path: Path,
) -> None:
    path = tmp_path / "bad-values.dat"
    write_snapshot(
        path,
        [
            (
                0,
                [
                    "0 0 -1",
                    "0 1 nan",
                    "1 0 2",
                    "1 1 3",
                ],
            )
        ],
    )

    report = audit_snapshot_file(path, require_nonnegative=True)
    violation_types = {item["type"] for item in report["violations"]}

    assert report["valid"] is False
    assert "negative_value" in violation_types
    assert "nonfinite_value" in violation_types

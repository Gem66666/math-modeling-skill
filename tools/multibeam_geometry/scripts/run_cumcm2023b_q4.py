from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from tools.multibeam_geometry.grid_planning import (
    evaluate_grid_plan,
    plan_banded_grid_lines,
    plan_parallel_grid_lines,
)
from tools.multibeam_geometry.terrain import (
    NAUTICAL_MILE,
    load_cumcm2023b_grid,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="生成 CUMCM 2023 B 题问题四的可复现平行测线基线。"
    )
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--opening-degrees", type=float, default=120.0)
    parser.add_argument("--target-overlap", type=float, default=0.10)
    parser.add_argument("--excessive-overlap-limit", type=float, default=0.20)
    parser.add_argument(
        "--band-height-cells",
        type=int,
        default=25,
        help="每个分带包含的纵向网格单元数；0 表示不分带。",
    )
    parser.add_argument(
        "--phase-candidates",
        type=int,
        default=5,
        help="每个分带比较的首线相位数量。",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    grid = load_cumcm2023b_grid(args.input)
    if args.band_height_cells == 0:
        plan = plan_parallel_grid_lines(
            grid,
            opening_degrees=args.opening_degrees,
            target_minimum_overlap=args.target_overlap,
            phase_candidate_count=args.phase_candidates,
        )
    else:
        plan = plan_banded_grid_lines(
            grid,
            band_height_cells=args.band_height_cells,
            opening_degrees=args.opening_degrees,
            target_minimum_overlap=args.target_overlap,
        )
    metrics = evaluate_grid_plan(
        grid,
        plan,
        excessive_overlap_limit=args.excessive_overlap_limit,
    )
    input_hash = hashlib.sha256(args.input.read_bytes()).hexdigest()

    args.output_dir.mkdir(parents=True, exist_ok=True)
    lines_path = args.output_dir / "survey-lines.csv"
    with lines_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "line_id",
                "x_m",
                "x_nautical_mile",
                "y_start_m",
                "y_stop_m",
                "length_m",
            ]
        )
        for line_id, line in enumerate(plan.lines, start=1):
            writer.writerow(
                [
                    line_id,
                    f"{line.x:.3f}",
                    f"{line.x / NAUTICAL_MILE:.6f}",
                    f"{line.y_start:.3f}",
                    f"{line.y_stop:.3f}",
                    f"{line.length:.3f}",
                ]
            )

    summary = {
        "input_sha256": input_hash,
        "coordinate_units": "metre",
        "opening_degrees": plan.opening_degrees,
        "target_minimum_overlap": plan.target_minimum_overlap,
        "line_count": len(plan.lines),
        "planning_method": plan.planning_method,
        "band_count": plan.band_count,
        "band_height_cells": args.band_height_cells,
        "phase_candidate_count": args.phase_candidates,
        "total_length_m": metrics.total_length,
        "uncovered_area_m2": metrics.uncovered_area,
        "uncovered_area_percentage": metrics.uncovered_area_percentage,
        "overlap_above_limit": args.excessive_overlap_limit,
        "overlap_above_limit_length_m": (
            metrics.overlap_above_limit_length
        ),
        "minimum_evaluated_overlap": metrics.minimum_overlap,
        "maximum_evaluated_overlap": metrics.maximum_overlap,
        "evaluation_cell_count": metrics.evaluation_cell_count,
        "line_file": lines_path.name,
        "method": (
            "north-south parallel segments; beam intersections solved "
            "on the original bilinear grid"
        ),
    }
    summary_path = args.output_dir / "summary.json"
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

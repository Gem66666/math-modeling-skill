from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from typing import Any


class ScheduleValidationError(ValueError):
    """Raised when the input schedule does not satisfy the expected schema."""


def _number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScheduleValidationError(f"{field} 必须是有限数值。")
    result = float(value)
    if not math.isfinite(result):
        raise ScheduleValidationError(f"{field} 必须是有限数值。")
    return result


def validate_schedule(data: dict[str, Any]) -> dict[str, Any]:
    """Validate a resource-event schedule and return violations and metrics."""
    horizon = _number(data.get("horizon"), "horizon")
    if horizon <= 0:
        raise ScheduleValidationError("horizon 必须大于 0。")

    raw_events = data.get("events")
    if not isinstance(raw_events, list):
        raise ScheduleValidationError("events 必须是数组。")

    violations: list[dict[str, Any]] = []
    event_by_id: dict[str, dict[str, Any]] = {}
    resource_events: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for index, raw_event in enumerate(raw_events):
        if not isinstance(raw_event, dict):
            raise ScheduleValidationError(f"events[{index}] 必须是对象。")

        event_id = raw_event.get("id")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ScheduleValidationError(f"events[{index}].id 必须是非空字符串。")
        if event_id in event_by_id:
            violations.append(
                {"type": "duplicate_event_id", "event_id": event_id}
            )
            continue

        start = _number(raw_event.get("start"), f"{event_id}.start")
        end = _number(raw_event.get("end"), f"{event_id}.end")
        resources = raw_event.get("resources")
        if (
            not isinstance(resources, list)
            or not resources
            or any(not isinstance(item, str) or not item.strip() for item in resources)
        ):
            raise ScheduleValidationError(
                f"{event_id}.resources 必须是非空字符串数组。"
            )

        unique_resources = list(dict.fromkeys(resources))
        if len(unique_resources) != len(resources):
            violations.append(
                {"type": "duplicate_resource_in_event", "event_id": event_id}
            )

        event = {
            **raw_event,
            "id": event_id,
            "start": start,
            "end": end,
            "resources": unique_resources,
        }
        event_by_id[event_id] = event

        if start < 0 or end > horizon or end <= start:
            violations.append(
                {
                    "type": "invalid_interval",
                    "event_id": event_id,
                    "start": start,
                    "end": end,
                    "horizon": horizon,
                }
            )

        for resource in unique_resources:
            resource_events[resource].append(event)

    for resource, events in sorted(resource_events.items()):
        ordered = sorted(events, key=lambda item: (item["start"], item["end"], item["id"]))
        for previous, current in zip(ordered, ordered[1:]):
            if current["start"] < previous["end"]:
                violations.append(
                    {
                        "type": "resource_overlap",
                        "resource": resource,
                        "events": [previous["id"], current["id"]],
                    }
                )

    raw_precedence = data.get("precedence", [])
    if not isinstance(raw_precedence, list):
        raise ScheduleValidationError("precedence 必须是数组。")
    for index, link in enumerate(raw_precedence):
        if not isinstance(link, dict):
            raise ScheduleValidationError(f"precedence[{index}] 必须是对象。")
        before_id = link.get("before")
        after_id = link.get("after")
        if before_id not in event_by_id or after_id not in event_by_id:
            violations.append(
                {
                    "type": "unknown_precedence_event",
                    "before": before_id,
                    "after": after_id,
                }
            )
            continue
        before = event_by_id[before_id]
        after = event_by_id[after_id]
        if after["start"] < before["end"]:
            violations.append(
                {
                    "type": "precedence_violation",
                    "before": before_id,
                    "after": after_id,
                }
            )

    completion_ids = data.get("completion_event_ids", [])
    if not isinstance(completion_ids, list):
        raise ScheduleValidationError("completion_event_ids 必须是数组。")
    unknown_completion_ids = [
        event_id for event_id in completion_ids if event_id not in event_by_id
    ]
    for event_id in unknown_completion_ids:
        violations.append(
            {"type": "unknown_completion_event", "event_id": event_id}
        )

    utilization = {}
    for resource, events in sorted(resource_events.items()):
        valid_duration = sum(
            max(0.0, min(event["end"], horizon) - max(event["start"], 0.0))
            for event in events
            if event["end"] > event["start"]
        )
        utilization[resource] = {
            "busy_time": valid_duration,
            "utilization": valid_duration / horizon,
            "event_count": len(events),
        }

    return {
        "valid": not violations,
        "horizon": horizon,
        "event_count": len(event_by_id),
        "completed_count": len(completion_ids) - len(unknown_completion_ids),
        "violations": violations,
        "resource_metrics": utilization,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="验证离散事件调度日志中的资源冲突、工序先后与时间边界。"
    )
    parser.add_argument("schedule", type=Path, help="调度 JSON 文件。")
    parser.add_argument("--output", type=Path, help="可选的 JSON 报告路径。")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    data = json.loads(args.schedule.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ScheduleValidationError("调度 JSON 顶层必须是对象。")
    report = validate_schedule(data)
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(text, encoding="utf-8")
        print(f"验证报告已保存：{args.output}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()

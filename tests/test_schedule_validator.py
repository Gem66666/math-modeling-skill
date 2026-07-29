from tools.schedule_validator.validator import validate_schedule


def valid_schedule() -> dict:
    return {
        "horizon": 30,
        "events": [
            {
                "id": "load-a",
                "start": 0,
                "end": 2,
                "resources": ["carrier", "machine-1"],
            },
            {
                "id": "process-a",
                "start": 2,
                "end": 12,
                "resources": ["machine-1"],
            },
            {
                "id": "load-b",
                "start": 2,
                "end": 4,
                "resources": ["carrier", "machine-2"],
            },
            {
                "id": "complete-a",
                "start": 12,
                "end": 14,
                "resources": ["carrier", "machine-1"],
            },
        ],
        "precedence": [
            {"before": "load-a", "after": "process-a"},
            {"before": "process-a", "after": "complete-a"},
        ],
        "completion_event_ids": ["complete-a"],
    }


def test_valid_schedule_reports_utilization_and_completion() -> None:
    result = validate_schedule(valid_schedule())

    assert result["valid"] is True
    assert result["completed_count"] == 1
    assert result["resource_metrics"]["carrier"]["busy_time"] == 6
    assert result["resource_metrics"]["machine-1"]["busy_time"] == 14


def test_resource_overlap_is_rejected() -> None:
    data = valid_schedule()
    data["events"].append(
        {
            "id": "conflict",
            "start": 1,
            "end": 3,
            "resources": ["carrier"],
        }
    )

    result = validate_schedule(data)

    assert result["valid"] is False
    assert any(item["type"] == "resource_overlap" for item in result["violations"])


def test_precedence_violation_is_rejected() -> None:
    data = valid_schedule()
    data["events"][3]["start"] = 11

    result = validate_schedule(data)

    assert result["valid"] is False
    assert any(
        item["type"] == "precedence_violation" for item in result["violations"]
    )


def test_out_of_horizon_event_is_rejected() -> None:
    data = valid_schedule()
    data["events"][3]["end"] = 31

    result = validate_schedule(data)

    assert result["valid"] is False
    assert any(item["type"] == "invalid_interval" for item in result["violations"])

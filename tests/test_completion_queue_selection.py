from openfooty.completion_queue_selection import select_queue_items


def _items(field_name: str, count: int) -> list[dict[str, str]]:
    return [{"field_name": field_name, "id": f"{field_name}-{index}"} for index in range(count)]


def test_selection_without_field_cap_keeps_queue_order():
    items = _items("kickoff_time_local", 5) + _items("venue", 5)

    selected = select_queue_items(items, limit=6)

    assert [item["id"] for item in selected] == [f"kickoff_time_local-{i}" for i in range(5)] + ["venue-0"]


def test_selection_caps_one_field_so_other_fields_are_reached():
    items = _items("kickoff_time_local", 20) + _items("venue", 20) + _items("round", 20)

    selected = select_queue_items(items, limit=12, max_per_field=4)

    assert len(selected) == 12
    assert [item["field_name"] for item in selected].count("kickoff_time_local") == 4
    assert [item["field_name"] for item in selected].count("venue") == 4
    assert [item["field_name"] for item in selected].count("round") == 4


def test_selection_keeps_field_priority_order():
    items = _items("kickoff_time_local", 3) + _items("status", 3) + _items("venue", 3)

    selected = select_queue_items(items, limit=6, max_per_field=2)

    assert [item["field_name"] for item in selected] == [
        "kickoff_time_local", "kickoff_time_local", "status", "status", "venue", "venue"
    ]


def test_offset_rotates_the_starting_point():
    items = [{"entity_key": str(index), "field_name": "venue"} for index in range(6)]
    selected = select_queue_items(items, limit=3, offset=4)
    assert [item["entity_key"] for item in selected] == ["4", "5", "0"]


def test_selection_caps_one_competition_so_other_competitions_are_reached():
    items = (
        [{"field_name": "home_score", "competition_id": "it-serie-a", "id": f"a-{i}"} for i in range(20)]
        + [{"field_name": "home_score", "competition_id": "eng-championship", "id": f"b-{i}"} for i in range(20)]
    )

    selected = select_queue_items(items, limit=10, max_per_field=10, max_per_competition=4)

    assert [item["id"] for item in selected] == [
        "a-0", "a-1", "a-2", "a-3", "b-0", "b-1", "b-2", "b-3"
    ]


def test_selection_without_competition_cap_keeps_field_order():
    items = (
        [{"field_name": "home_score", "competition_id": "it-serie-a", "id": f"a-{i}"} for i in range(6)]
        + [{"field_name": "home_score", "competition_id": "eng-championship", "id": f"b-{i}"} for i in range(6)]
    )

    selected = select_queue_items(items, limit=8, max_per_field=8)

    assert [item["id"] for item in selected] == [f"a-{i}" for i in range(6)] + ["b-0", "b-1"]

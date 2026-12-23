from typing import Any

DEFAULT_MEMBERS: dict[str, Any] = {
    "People": 3,
    "Adult": 2,
    "children": 1,
    "Trip_from": "Hyderabad",
    "Trip_To": "Bali",
    "Type_of_trip": "Family trip",
    "Duration_days": 10,
    "budget": 250000,
    "Guide_needed": "yes",
    "Allergy_or_Medical_condition": "No",
    "Comfort_type": "normal / moderate",
    "expected_plan_date": "2nd January 2027",
}


def members_collector(state: dict[str, Any]) -> dict[str, Any]:
    """Merge caller-provided trip details with defaults so custom requests work."""
    provided = state.get("members") or {}
    merged = {**DEFAULT_MEMBERS, **provided}
    return {"members": merged}

from typing import Any

from llm import invoke_llm
from search_tool import search_many


def spot_recommendation(state: dict[str, Any]) -> dict[str, Any]:
    members = state.get("members", {})
    planning = state.get("planning", "")
    accommodation = state.get("room_booking", "")
    destination = members.get("Trip_To", "")
    travel_date = members.get("expected_plan_date", "")

    live_search = search_many(
        [
            (
                "Top attractions & hidden gems",
                f"top places to visit and hidden gems in {destination} timings entry fee",
            ),
            (
                "Food, shopping & seasonal tips",
                f"best local food shopping markets in {destination} weather tips {travel_date}",
            ),
        ],
        num_results=4,
    )

    prompt = f"""
Role:
You are an experienced travel guide and destination researcher who knows both iconic must-visit landmarks and quieter local gems.

Context:
The client wants practical sightseeing, food, and shopping recommendations aligned with their trip plan, hotel area, and group comfort.

Member Details:
- Destination: {destination}
- Travelers: {members.get('People')} ({members.get('Adult')} adults, {members.get('children')} children)
- Trip Type: {members.get('Type_of_trip')}
- Duration: {members.get('Duration_days')} days starting {travel_date}
- Guide Needed: {members.get('Guide_needed')}
- Comfort Type: {members.get('Comfort_type')}
- Allergy / Medical Condition: {members.get('Allergy_or_Medical_condition')}

Real-Time Web Search Results:
{live_search}

Trip Plan:
{planning}

Accommodation Details:
{accommodation}

Task:
- Suggest the best must-visit attractions, hidden gems, and nearby spots organized logically (e.g., day-by-day or by area) to minimize travel fatigue.
- Recommend local food/dishes and family/group-friendly dining areas (respecting any allergy/medical notes).
- Mention worthwhile shopping areas and local markets.
- Include ideal visiting timings, approximate entry costs (marked as estimates to verify), and clear do's and don'ts (dress codes, scams to avoid, weather/season tips for {members.get('expected_plan_date')}).
- Do not fabricate unverified details; keep recommendations realistic for the group size and duration.

Output:
Keep it clean, concise, and easy to follow using Markdown tables and bullet lists, with a brief note explaining why each spot is included.
"""
    return {"spots": invoke_llm(prompt)}

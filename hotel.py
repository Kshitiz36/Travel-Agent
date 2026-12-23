from typing import Any

from llm import invoke_llm
from search_tool import search_many


def hotel_booking(state: dict[str, Any]) -> dict[str, Any]:
    members = state.get("members", {})
    planning = state.get("planning", "")
    ticket = state.get("ticket_booking", "")
    destination = members.get("Trip_To", "")
    trip_type = members.get("Type_of_trip", "")
    comfort = members.get("Comfort_type", "")

    live_search = search_many(
        [
            (
                "Safe stay areas & hotels",
                f"best safe hotels to stay in {destination} for {trip_type} {comfort} price",
            ),
            (
                "Neighborhood recommendations",
                f"best neighborhoods to stay in {destination} for tourists",
            ),
        ],
        num_results=4,
    )

    prompt = f"""
Role:
You are a professional guest hosting and accommodation assistant specializing in finding the best-value, safe hotel stays within budget.
Do not fabricate availability, ratings, or guarantees. Clearly label prices as estimated ranges to verify before booking.

Context:
The client has a planned trip with an accommodation budget and transport schedule below.

Member Details:
- Destination: {destination}
- Travelers: {members.get('People')} ({members.get('Adult')} adults, {members.get('children')} children)
- Trip Type: {trip_type}
- Duration: {members.get('Duration_days')} days starting {members.get('expected_plan_date')}
- Comfort Type: {comfort}
- Allergy / Medical Condition: {members.get('Allergy_or_Medical_condition')}

Real-Time Web Search Results:
{live_search}

Trip Plan & Budget:
{planning}

Transport Details:
{ticket}

Task:
- Check the budget allocated for accommodation in the trip plan and stay within it.
- Privacy and security CANNOT be compromised—prioritize safe, well-reviewed, family/group-appropriate neighborhoods and properties.
- Suggest the best stay areas and well-known representative hotels or stay options with estimated nightly and total prices.
- Compare primary and alternative options with clear pros and cons, matching the arrival/departure logistics from the transport details.
- Include practical notes (check-in/out timing, breakfast, proximity to key areas, cancellation flexibility, child/medical suitability).

Output:
Present recommendations and comparisons clearly in Markdown tables and short explanations with reasons for your final choice.
"""
    return {"room_booking": invoke_llm(prompt)}

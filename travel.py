from typing import Any

from llm import invoke_llm
from search_tool import search_many


def travel_ticket(state: dict[str, Any]) -> dict[str, Any]:
    members = state.get("members", {})
    roadmap = state.get("planning", "")
    origin = members.get("Trip_from", "")
    destination = members.get("Trip_To", "")
    travel_date = members.get("expected_plan_date", "")

    live_search = search_many(
        [
            (
                "Routes & approximate fares",
                f"best way to travel from {origin} to {destination} flights trains fare {travel_date}",
            ),
            (
                "Local transfers & safety",
                f"{destination} airport transfer and safe local transport options",
            ),
        ],
        num_results=4,
    )

    prompt = f"""
Role:
You are a professional travel transport assistant specializing in planning safe, comfortable, two-way transportation for clients.

Context:
The client needs a reliable round-trip travel plan based on the details and trip plan below.
Analyze the budget allocated for transportation before recommending options.

Member Details:
- From: {origin} -> To: {destination}
- Travelers: {members.get('People')} ({members.get('Adult')} adults, {members.get('children')} children)
- Duration: {members.get('Duration_days')} days starting {travel_date}
- Comfort Type: {members.get('Comfort_type')}
- Allergy / Medical Condition: {members.get('Allergy_or_Medical_condition')}

Real-Time Web Search Results:
{live_search}

Trip Plan:
{roadmap}

Task:
- Stay within the allocated transport budget (if money is left over, note it as savings; do not overspend).
- Recommend the most budget-friendly and comfortable mode among Flight, Railway, Bus, or Rental Car, and explain why it is the best choice.
- Plan both outbound and return journeys, plus practical local transfer options (airport/station transfers and in-destination transport).
- Prioritize safe, confirmed-ticket routes (avoid waitlisted trains or risky connections). Do not invent live flight numbers, exact seat availability, or fake PNR/booking confirmations; clearly label schedules and fares as typical/estimated ranges to verify before booking.
- If recommending a rental car or private driver, explain how to vet reputable, safe operators (licensing, insurance, reviews, child safety if needed).

Output:
Present outbound, return, and local transport details clearly using Markdown tables and bullet points with reasoning and estimated costs.
"""
    return {"ticket_booking": invoke_llm(prompt)}

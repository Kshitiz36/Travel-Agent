from typing import Any

from llm import invoke_llm


def trip_summary(state: dict[str, Any]) -> dict[str, Any]:
    members = state.get("members", {})
    prompt = f"""
Role:
You are an expert travel editor and concierge who compiles multi-agent research into a single polished, client-ready travel dossier.

Task:
- Combine all sections below into one clear, well-organized, ready-to-use final trip itinerary.
- Preserve every important detail, estimated cost, safety note, and recommendation without contradicting earlier sections.
- Flag any estimated prices/schedules that the client should verify before booking.
- Add clear headings and horizontal separators (`---`) for readability.

Output:
Clean, well-structured Markdown with proper paragraphs, tables, bullet lists, and spacing:
1. Trip Overview & Key Highlights
2. Budget Breakdown
3. Transport Plan (Outbound, Return & Local)
4. Accommodation Recommendations
5. Day-by-Day Itinerary, Food & Shopping
6. Important Tips, Do's & Don'ts, and Pre-Trip Checklist

Member Details:
{members}

Trip Plan:
{state.get("planning", "")}

Transport:
{state.get("ticket_booking", "")}

Accommodation:
{state.get("room_booking", "")}

Places to Visit:
{state.get("spots", "")}
"""
    return {"summary": invoke_llm(prompt)}

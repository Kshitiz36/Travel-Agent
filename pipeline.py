from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from email_agent import email_sender
from hotel import hotel_booking
from members import members_collector
from planner import trip_planner
from spots import spot_recommendation
from summary import trip_summary
from travel import travel_ticket


class TravelState(TypedDict, total=False):
    members: dict[str, Any]
    email: str
    planning: str
    ticket_booking: str
    room_booking: str
    spots: str
    summary: str
    email_status: dict[str, Any]


def build_graph():
    graph = StateGraph(TravelState)

    graph.add_node("members_collector", members_collector)
    graph.add_node("trip_planner", trip_planner)
    graph.add_node("travel_ticket", travel_ticket)
    graph.add_node("hotel_booking", hotel_booking)
    graph.add_node("spot_recommendation", spot_recommendation)
    graph.add_node("trip_summary", trip_summary)
    graph.add_node("email_sender", email_sender)

    graph.add_edge(START, "members_collector")
    graph.add_edge("members_collector", "trip_planner")
    graph.add_edge("trip_planner", "travel_ticket")
    graph.add_edge("travel_ticket", "hotel_booking")
    graph.add_edge("hotel_booking", "spot_recommendation")
    graph.add_edge("spot_recommendation", "trip_summary")
    graph.add_edge("trip_summary", "email_sender")
    graph.add_edge("email_sender", END)

    return graph.compile()


display = build_graph()


if __name__ == "__main__":
    result = display.invoke({})
    print(result.get("summary", "No summary generated."))
    status = result.get("email_status")
    if status:
        print("\nEmail status:", status.get("message"))

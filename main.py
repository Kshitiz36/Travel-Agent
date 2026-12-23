import json
import os
from pathlib import Path
import time
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from email_agent import is_email_configured, send_itinerary_email
from pipeline import display
from search_tool import is_search_configured

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

PIPELINE_STEPS: list[tuple[str, str]] = [
    ("members_collector", "Preparing traveler profile"),
    ("trip_planner", "Building itinerary and budget allocation"),
    ("travel_ticket", "Planning outbound, return, and local transport"),
    ("hotel_booking", "Selecting safe, budget-matched stays"),
    ("spot_recommendation", "Curating attractions, food, and shopping"),
    ("trip_summary", "Compiling final travel dossier"),
    ("email_sender", "Sending itinerary to your email"),
]
STEP_LABELS = dict(PIPELINE_STEPS)

app = FastAPI(title="Trip Managing Agent API")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


class TripRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "initial_state": {
                    "email": "traveler@example.com",
                    "members": {
                        "People": 3,
                        "Adult": 2,
                        "children": 1,
                        "Trip_from": "Hyderabad",
                        "Trip_To": "Bali",
                        "Type_of_trip": "Family trip",
                        "Duration_days": 10,
                        "budget": 200000,
                        "Guide_needed": "yes",
                        "Allergy_or_Medical_condition": "No",
                        "Comfort_type": "normal / moderate",
                        "expected_plan_date": "2nd January 2027",
                    },
                }
            }
        }
    )

    initial_state: Optional[Dict[str, Any]] = None


class SendEmailRequest(BaseModel):
    email: str
    summary: str
    members: Optional[Dict[str, Any]] = None


def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _format_result(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "keys": list(result.keys()),
        "members": result.get("members"),
        "summary": result.get("summary"),
        "planning": result.get("planning"),
        "ticket_booking": result.get("ticket_booking"),
        "room_booking": result.get("room_booking"),
        "spots": result.get("spots"),
        "email_status": result.get("email_status"),
    }


@app.get("/", include_in_schema=False)
def home():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(index_file)
    return {"status": "running", "docs": "/docs"}


@app.get("/api/status")
def api_status():
    api_key_ready = bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    model_name = os.getenv("MODEL", "gemini-2.5-flash-lite").strip()
    return {
        "status": "running",
        "api_key_configured": api_key_ready,
        "serper_configured": is_search_configured(),
        "email_configured": is_email_configured(),
        "model": model_name,
        "docs": "/docs",
    }


@app.post("/send-email")
def send_email(request: SendEmailRequest):
    status = send_itinerary_email(
        to_email=request.email,
        summary_md=request.summary,
        members=request.members or {},
    )
    if not status.get("sent"):
        raise HTTPException(status_code=400, detail=status.get("message", "Email failed."))
    return status


@app.post("/plan-trip")
def plan_trip(request: TripRequest = TripRequest()):
    try:
        result = display.invoke(request.initial_state or {})
        return _format_result(result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/plan-trip/stream")
def plan_trip_stream(request: TripRequest = TripRequest()):
    initial_state = request.initial_state or {}

    def event_generator():
        state: dict[str, Any] = dict(initial_state)
        start = time.perf_counter()
        completed = 0
        total = len(PIPELINE_STEPS)

        yield _sse(
            {
                "event": "start",
                "total": total,
                "steps": [{"node": n, "label": l} for n, l in PIPELINE_STEPS],
            }
        )

        try:
            for update in display.stream(initial_state, stream_mode="updates"):
                if not isinstance(update, dict):
                    continue
                for node_name, node_output in update.items():
                    if isinstance(node_output, dict):
                        state.update(node_output)
                    completed += 1
                    yield _sse(
                        {
                            "event": "step",
                            "node": node_name,
                            "label": STEP_LABELS.get(node_name, node_name),
                            "completed": completed,
                            "total": total,
                            "elapsed": round(time.perf_counter() - start, 1),
                        }
                    )

            yield _sse(
                {
                    "event": "done",
                    "elapsed": round(time.perf_counter() - start, 1),
                    "result": _format_result(state),
                }
            )
        except Exception as e:
            yield _sse({"event": "error", "detail": str(e)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )

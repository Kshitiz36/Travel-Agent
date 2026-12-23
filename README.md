# Multi-Agent Travel Planner

A FastAPI + LangGraph travel planning agent powered by Google Gemini, complete with a built-in web UI served directly by FastAPI and live step-by-step streaming progress.

🚀 **Live App:** [View on Azure](https://travel-agent-ka-fye9efecgfbwbta2.indiasouthcentral-01.azurewebsites.net/)



## Pipeline Flow

`members_collector` → `trip_planner` → `travel_ticket` → `hotel_booking` → `spot_recommendation` → `trip_summary` → `email_sender`

## Project Structure

- `main.py` — FastAPI server serving the web UI (`/`), status (`/api/status`), sync API (`/plan-trip`), SSE stream (`/plan-trip/stream`), and email endpoint (`/send-email`)
- `static/` — Built-in web UI (`index.html`, `styles.css`, `app.js`) with sample presets, email input, live agent progress, Markdown table rendering, resend email, copy/raw toggle, and `.md` download
- `pipeline.py` — LangGraph `StateGraph` definition and CLI runner
- `llm.py` — Gemini LLM configuration and response text helper (`.env`-driven)
- `search_tool.py` — Real-time Google Search tool powered by Serper (`SERPER_API_KEY`)
- `email_agent.py` — SMTP email agent that delivers an HTML + Markdown itinerary with a `.md` attachment
- `members.py` — Default trip profile merged with caller-provided details
- `planner.py` — Overall itinerary and budget allocation agent
- `travel.py` — Round-trip and local transport planning agent
- `hotel.py` — Safe, budget-matched accommodation agent
- `spots.py` — Attractions, food, shopping, and tips agent
- `summary.py` — Final Markdown travel dossier compiler

## Setup

1. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   ```powershell
   copy .env.example .env
   ```
   Then edit `.env` (no spaces around `=`) and add:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   MODEL=gemini-2.5-flash-lite
   SERPER_API_KEY=your_serper_api_key_here
   SMTP_HOST=smtp.gmail.com
   SMTP_PORT=587
   SMTP_USER=your_email@gmail.com
   SMTP_PASSWORD=your_app_password_here
   SMTP_FROM=your_email@gmail.com
   ```
   - `GEMINI_API_KEY` is required for Gemini.
   - `SERPER_API_KEY` enables real-time Google search for transport, hotels, and sightseeing (get a key at https://serper.dev). If omitted, the planner still works using general model knowledge and marks prices/schedules as estimates.
   - `SMTP_*` enables the email agent to send itineraries to the address entered in the UI (for Gmail, create a 16-character **App Password** under Google Account → Security → 2-Step Verification → App passwords).

## Run the Web UI & API

```powershell
uvicorn main:app --reload
```

- Web UI: `http://127.0.0.1:8000`
- Swagger API docs: `http://127.0.0.1:8000/docs`

You can also call `POST /plan-trip` directly with `{}` (uses defaults) or custom traveler details:

```json
{
  "initial_state": {
    "members": {
      "People": 2,
      "Adult": 2,
      "children": 0,
      "Trip_from": "Mumbai",
      "Trip_To": "Jaipur",
      "Type_of_trip": "Weekend getaway",
      "Duration_days": 3,
      "budget": 40000,
      "Guide_needed": "no",
      "Allergy_or_Medical_condition": "No",
      "Comfort_type": "moderate",
      "expected_plan_date": "15th March 2027"
    }
  }
}
```

## Run via CLI

```powershell
python pipeline.py
```

## Run with Docker

Build the image:

```powershell
docker build -t travel-planner-agent .
```

Run the container (passing your `.env` file at runtime so your API key is never baked into the image):

```powershell

docker run --rm -p 8000:8000 --env-file .env travel-planner-agent
```
Then open `http://127.0.0.1:8000` (UI) or `http://127.0.0.1:8000/docs` (API docs).
```
-- KSHITIZ ANAND -  [anandkshitiz12179@gmail.com](mailto:anandkshitiz12179@gmail.com)


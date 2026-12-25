# ✈️ Travel Planner Agent

An agentic AI web app: enter a destination, days and budget (INR), and the agent plans an itinerary using live weather, real places and a budget split.

## How the agent works
The LLM uses **function calling**: it decides which tool to call and when, reads the results, then writes the itinerary.

| Tool | Source | Key needed |
|------|--------|-----------|
| `get_weather` | Open-Meteo forecast + geocoding | No |
| `search_places` | Wikipedia GeoSearch | No |
| `budget_calculator` | Python function | No |

Loop: user request → the model picks tools → backend runs them → results go back to the model → (repeat, max 8 steps) → final itinerary JSON → frontend renders it. The "Agent activity" panel shows every tool call.

## Tech Stack
Python, FastAPI, Pydantic, Groq API (Llama 3.3, function calling), httpx, HTML, CSS, JavaScript

## Structure
```
backend/main.py    REST API (/api/plan, /api/health)
backend/agent.py   agent loop + tool declarations
backend/tools.py   weather, places, budget tools
frontend/          index.html, style.css, script.js
```

## Run locally
```bash
pip install -r requirements.txt
cp .env.example .env     # put your GROQ_API_KEY inside
uvicorn backend.main:app --reload
```
Open http://localhost:8000 (API docs at /docs)

## Limitations
- Weather forecast covers the next 16 days only
- Place search is limited to ~10 km around the destination
- Costs in the itinerary are AI estimates

## Author
Megha, B.Tech CSE, Rungta International Skills University

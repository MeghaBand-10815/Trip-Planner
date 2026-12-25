# Travel Trip-Planner
# ✈️ Travel Planner Agent

An agentic AI web app that plans a trip from a destination, number of days and budget (in INR). Instead of following a fixed script, the AI decides which tools to call (live weather, real places, budget split) and then builds a day-wise itinerary.

## Features
- LLM function calling: the model chooses which tool to run and when (up to 8 steps)
- Live weather forecast, real nearby attractions and a budget breakdown
- Day-wise itinerary with estimated costs and a within-budget check
- Agent activity log in the UI showing every tool call
- Error handling for rate limits, invalid keys and malformed model output (JSON repair fallback)

## How It Works
1. The user enters a destination, days, budget and travelers on the web page.
2. The FastAPI backend validates the request and sends it to the LLM along with the available tools.
3. The model calls tools; the backend runs them and sends the results back to the model.
4. The model returns a structured JSON itinerary, which the frontend renders as cards and budget bars.

## Tools
| Tool | Data source | API key needed |
|------|-------------|----------------|
| `get_weather` | Open-Meteo (geocoding + forecast) | No |
| `search_places` | Wikipedia GeoSearch | No |
| `budget_calculator` | Python function | No |

## Tech Stack
Python, FastAPI, Pydantic, Groq API (LLM with function calling), httpx, HTML, CSS, JavaScript

## Project Structure
```
backend/
  main.py     # REST API: /api/plan, /api/health
  agent.py    # tool-calling loop, JSON repair
  tools.py    # weather, places, budget tools
frontend/
  index.html, style.css, script.js
requirements.txt
.env.example
```

## Run Locally
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env         # then add your GROQ_API_KEY inside .env
uvicorn backend.main:app --reload
```
Open http://localhost:8000

Get a free Groq API key at https://console.groq.com/keys

> Note: Groq retires models from time to time. If you see a `model_not_found` error, change the `MODEL` value in `backend/agent.py` to a model listed in your Groq account.

## Limitations
- Weather forecast covers the next 16 days only
- Place search covers about 10 km around the destination, so cities work better than whole states
- Costs in the itinerary are AI estimates

## Future Improvements
- Reviewer agent that checks the plan against the budget
- Save past trips in a database
- Map view and deployment with a live link

## Author
Megha Band, B.Tech CSE, Rungta International Skills University

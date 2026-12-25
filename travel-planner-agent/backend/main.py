"""FastAPI backend: /api/plan + serves the frontend."""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agent import get_client, plan_trip

load_dotenv(override=True)
app = FastAPI(title="Travel Planner Agent API")
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


class PlanRequest(BaseModel):
    destination: str = Field(min_length=2, max_length=80)
    days: int = Field(3, ge=1, le=10)
    budget_inr: int = Field(15000, ge=1000, le=10_000_000)
    travelers: int = Field(1, ge=1, le=10)
    interests: list[str] = []


@app.get("/api/health")
def health():
    return {"status": "ok", "api_key_configured": bool(os.getenv("GROQ_API_KEY"))}


@app.post("/api/plan")
def plan(req: PlanRequest):
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise HTTPException(500, "GROQ_API_KEY is not set on the server (check your .env file).")
    try:
        client = get_client(api_key)
        itinerary, trace = plan_trip(client, req.destination.strip(), req.days, req.budget_inr,
                                     req.travelers, [i.strip() for i in req.interests[:5] if i.strip()])
    except Exception as e:
        msg = str(e)
        print("ERROR:", msg)
        low = msg.lower()
        if "429" in msg or "rate" in low and "limit" in low:
            raise HTTPException(429, "Groq free limit reached. Please wait a minute and try again.")
        if "401" in msg or "invalid api key" in low:
            raise HTTPException(502, "Groq says the API key is invalid. Check GROQ_API_KEY in your .env file.")
        raise HTTPException(502, f"AI service error: {msg[:200]}")

    if not isinstance(itinerary, dict) or "days" not in itinerary:
        raise HTTPException(502, "The itinerary came back in the wrong format. Please try again.")
    return {"itinerary": itinerary, "trace": trace}


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

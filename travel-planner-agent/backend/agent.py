"""Agent loop: the LLM (Groq) decides which tool to call and when (function calling)."""
import json
import os
import re

from dotenv import load_dotenv
from groq import Groq

load_dotenv(override=True)

from backend.tools import run_tool  # noqa: E402

MODEL = "openai/gpt-oss-120b"
MAX_STEPS = 8

SYSTEM = (
    "You are a travel planner agent for Indian travelers. You MUST use your tools before planning: "
    "get_weather for the forecast, search_places for real attractions, and budget_calculator for the budget split. "
    "Plan only around places returned by search_places (you may add local food or experiences, with realistic INR estimates). "
    "Keep total cost within the user's budget in INR. If a tool returns an error, continue and mention the info is unavailable. "
    "When you have gathered enough information, reply with ONLY a JSON object, no extra text."
)

SCHEMA_HINT = """{
  "destination": "string",
  "summary": "2 sentence overview",
  "total_estimated_cost_inr": number,
  "within_budget": true or false,
  "budget_breakdown": [{"category": "Stay", "amount_inr": number}],
  "days": [{"day": 1, "title": "string", "weather": "short weather note",
            "activities": [{"time": "Morning", "place": "string", "note": "string", "cost_inr": number}]}],
  "tips": ["string"]
}"""

TOOLS = [
    {"type": "function", "function": {
        "name": "get_weather",
        "description": "Get the daily weather forecast for a city for the next N days (max 16).",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City or place name, e.g. Goa"},
            "days": {"type": "integer", "description": "Number of days of forecast"}},
            "required": ["city", "days"]}}},
    {"type": "function", "function": {
        "name": "search_places",
        "description": "Find real tourist attractions near a city.",
        "parameters": {"type": "object", "properties": {
            "city": {"type": "string", "description": "City or place name"},
            "interest": {"type": "string", "description": "Optional interest keyword like beach, temple, fort"},
            "radius_km": {"type": "integer", "description": "Search radius in km (max 10)"}},
            "required": ["city"]}}},
    {"type": "function", "function": {
        "name": "budget_calculator",
        "description": "Split a total trip budget in INR into categories and per-day amounts.",
        "parameters": {"type": "object", "properties": {
            "total_budget_inr": {"type": "number", "description": "Total budget in INR"},
            "days": {"type": "integer", "description": "Trip length in days"},
            "travelers": {"type": "integer", "description": "Number of travelers"}},
            "required": ["total_budget_inr", "days"]}}},
]


def get_client(api_key):
    return Groq(api_key=api_key, timeout=60)


def _parse_json(text):
    match = re.search(r"\{.*\}", text or "", re.S)
    if not match:
        raise ValueError("The model did not return valid JSON")
    return json.loads(match.group(0))


def plan_trip(client, destination, days, budget_inr, travelers, interests):
    """Returns (plan_dict, trace_list). trace = which tools the agent called."""
    prompt = (
        f"Plan a {days}-day trip to {destination} for {travelers} traveler(s) with a total budget of "
        f"INR {budget_inr}. Interests: {', '.join(interests) if interests else 'general sightseeing'}.\n"
        f"Final answer must be ONLY JSON in this shape:\n{SCHEMA_HINT}"
    )
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]

    trace, final_text = [], None
    for step in range(1, MAX_STEPS + 1):
        try:
            resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS,
                                                  tool_choice="auto", max_tokens=4000)
        except Exception as e:
            if "tool_use_failed" in str(e):  # model formatted a tool call badly; let it retry
                trace.append({"step": step, "type": "final", "message": "Model made a bad tool call, retrying"})
                continue
            raise
        msg = resp.choices[0].message
        if not msg.tool_calls:
            final_text = msg.content
            trace.append({"step": step, "type": "final", "message": "Agent wrote the final itinerary"})
            break

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [{"id": tc.id, "type": "function",
                            "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                           for tc in msg.tool_calls],
        })
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            result = run_tool(tc.function.name, args)
            trace.append({"step": step, "type": "tool", "tool": tc.function.name, "args": args,
                          "ok": "error" not in result,
                          "result_preview": json.dumps(result, ensure_ascii=False)[:300]})
            messages.append({"role": "tool", "tool_call_id": tc.id, "name": tc.function.name,
                             "content": json.dumps(result, ensure_ascii=False)})

    try:
        return _parse_json(final_text), trace
    except Exception:
        # Repair step: ask again for pure JSON, without tools
        messages.append({"role": "user", "content": f"Now output the final itinerary ONLY as JSON in this shape:\n{SCHEMA_HINT}"})
        repair = client.chat.completions.create(model=MODEL, messages=messages,
                                                response_format={"type": "json_object"}, max_tokens=4000)
        trace.append({"step": len(trace) + 1, "type": "final", "message": "Fixed the JSON format (repair step)"})
        return _parse_json(repair.choices[0].message.content), trace

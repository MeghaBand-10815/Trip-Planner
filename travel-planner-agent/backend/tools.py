"""Tools the agent can call. All three are free and need no API key."""
import inspect

import httpx

HEADERS = {"User-Agent": "TravelPlannerAgent/1.0 (student project)"}

WEATHER_CODES = {
    0: "Clear sky", 1: "Mainly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain", 71: "Light snow", 73: "Snow",
    75: "Heavy snow", 80: "Rain showers", 81: "Rain showers", 82: "Violent rain showers",
    95: "Thunderstorm", 96: "Thunderstorm with hail", 99: "Thunderstorm with hail",
}


def _get(url, params):
    r = httpx.get(url, params=params, headers=HEADERS, timeout=15)
    r.raise_for_status()
    return r.json()


def geocode(city):
    """City ka naam -> latitude/longitude (Open-Meteo Geocoding)."""
    data = _get("https://geocoding-api.open-meteo.com/v1/search", {"name": city, "count": 1, "language": "en"})
    results = data.get("results")
    if not results:
        raise ValueError(f"Place '{city}' not found")
    r = results[0]
    return r["latitude"], r["longitude"], r.get("name", city)


def get_weather(city, days=3):
    """Next N din ka weather forecast (Open-Meteo, max 16 din)."""
    days = max(1, min(int(days), 16))
    lat, lon, name = geocode(city)
    data = _get(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": lat,
            "longitude": lon,
            "daily": "weathercode,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            "timezone": "auto",
            "forecast_days": days,
        },
    )
    d = data["daily"]
    forecast = [
        {
            "date": d["time"][i],
            "condition": WEATHER_CODES.get(d["weathercode"][i], "Unknown"),
            "max_c": d["temperature_2m_max"][i],
            "min_c": d["temperature_2m_min"][i],
            "rain_chance_pct": d["precipitation_probability_max"][i],
        }
        for i in range(len(d["time"]))
    ]
    return {"city": name, "forecast": forecast}


def search_places(city, interest="", radius_km=10):
    """City ke aaspaas ki famous jagah (Wikipedia GeoSearch, free)."""
    lat, lon, name = geocode(city)
    radius_m = max(1, min(int(radius_km), 10)) * 1000  # API max 10 km
    data = _get(
        "https://en.wikipedia.org/w/api.php",
        {
            "action": "query", "generator": "geosearch", "ggscoord": f"{lat}|{lon}",
            "ggsradius": radius_m, "ggslimit": 20, "prop": "extracts",
            "exintro": 1, "explaintext": 1, "exsentences": 1, "exlimit": "max", "format": "json",
        },
    )
    pages = sorted(data.get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    places = [{"name": p["title"], "about": (p.get("extract") or "")[:160]} for p in pages]
    if interest:
        key = interest.lower()
        places.sort(key=lambda p: key not in (p["name"] + p["about"]).lower())
    if not places:
        return {"city": name, "places": [], "note": "No places found in this radius"}
    return {"city": name, "places": places[:12]}


def budget_calculator(total_budget_inr, days, travelers=1):
    """Budget ko categories mein baanta hai aur per-day / per-person amount batata hai."""
    total, days, travelers = float(total_budget_inr), max(1, int(days)), max(1, int(travelers))
    split = {"Stay": 0.40, "Food": 0.25, "Local transport": 0.15, "Activities": 0.12, "Buffer": 0.08}
    breakdown = {k: round(total * v) for k, v in split.items()}
    per_person_per_day = round(total / days / travelers)
    if per_person_per_day < 1500:
        level = "tight (budget stay, street food, public transport)"
    elif per_person_per_day < 4000:
        level = "comfortable (mid-range stay and food)"
    else:
        level = "luxury friendly"
    return {
        "total_inr": round(total),
        "per_day_inr": round(total / days),
        "per_person_per_day_inr": per_person_per_day,
        "level": level,
        "breakdown_inr": breakdown,
    }


TOOL_FUNCS = {
    "get_weather": get_weather,
    "search_places": search_places,
    "budget_calculator": budget_calculator,
}


def run_tool(name, args):
    """Tool chalao; error aaye toh crash nahi, error agent ko wapas bhejo."""
    func = TOOL_FUNCS.get(name)
    if not func:
        return {"error": f"Unknown tool: {name}"}
    try:
        allowed = inspect.signature(func).parameters
        clean = {k: v for k, v in args.items() if k in allowed and v is not None}
        return func(**clean)
    except Exception as e:
        return {"error": str(e)}

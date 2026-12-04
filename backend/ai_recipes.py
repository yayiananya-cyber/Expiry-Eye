"""Recipe Rescue - real Gemini API calls, made server-side only.

The API key lives in the GEMINI_API_KEY environment variable and never reaches the
browser. We call Gemini's REST endpoint with `requests`.
Recipes are *ideas*, not food-safety assessments (Project Guide 2.5 / 15).
"""
import json
import os
import re

import requests

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
SAFETY_NOTICE = ("Recipe ideas are not a food-safety check. Do not use any food that looks or smells "
                 "spoiled, is past a use-by date, or was stored improperly.")
DIETARY_OPTIONS = ["Vegetarian", "Vegan", "Gluten-free", "Dairy-free", "Nut-free", "Egg-free", "Halal", "Jain"]


class RecipeError(Exception):
    def __init__(self, message, status=502):
        super().__init__(message)
        self.message, self.status = message, status


def build_prompt(ingredients, dietary, count):
    lines = []
    for ing in ingredients:
        tag = {"urgent": "USE FIRST (labelled date within 2 days)",
               "expiring_soon": "use soon (labelled date within 5 days)"}.get(ing.get("expiry_key"), "")
        qty = f"{ing['quantity']} {ing['unit']}".strip()
        lines.append(f"- {ing['name']} ({qty}){' - ' + tag if tag else ''}")
    diet = ", ".join(dietary) if dietary else "none"
    return f"""You are a careful home-cooking assistant. Suggest {count} simple recipes using the pantry ingredients below.

Pantry ingredients:
{chr(10).join(lines)}

Dietary preferences: {diet}

Rules:
- Build recipes mainly from the listed ingredients; prioritise ones tagged USE FIRST, then "use soon".
- Common staples (salt, oil, water, basic spices) may be assumed; anything else not listed must go in "additional_ingredients".
- Respect every dietary preference strictly.
- Only suggest food that is safe to cook from fresh, properly stored ingredients. Never suggest eating anything that looks, smells or is described as spoiled, mouldy, contaminated or improperly stored.
- Do NOT claim any ingredient is safe or fresh. Do not give food-safety judgments.
- Keep steps short and practical.

Respond with ONLY valid JSON, no markdown, in exactly this shape:
{{"recipes": [{{"name": "string", "cooking_time_minutes": 20,
  "required_ingredients": ["ingredient from the pantry list"],
  "additional_ingredients": ["ingredient to buy, may be empty"],
  "steps": ["step 1", "step 2"]}}]}}"""


def parse_recipes(raw_text):
    """Extract + validate the JSON recipe payload from model text."""
    text = raw_text.strip()
    text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if not m:
            raise RecipeError("The AI response was not valid JSON. Try again.")
        try:
            payload = json.loads(m.group(0))
        except json.JSONDecodeError:
            raise RecipeError("The AI response was not valid JSON. Try again.")
    recipes = payload.get("recipes") if isinstance(payload, dict) else None
    if not isinstance(recipes, list) or not recipes:
        raise RecipeError("The AI returned no recipes. Try again.")
    clean = []
    for r in recipes:
        if not isinstance(r, dict) or not r.get("name") or not isinstance(r.get("steps"), list) or not r["steps"]:
            continue
        try:
            minutes = int(r.get("cooking_time_minutes") or 0)
        except (TypeError, ValueError):
            minutes = 0
        clean.append({
            "name": str(r["name"])[:100],
            "cooking_time_minutes": minutes if minutes > 0 else None,
            "required_ingredients": [str(x)[:80] for x in (r.get("required_ingredients") or [])][:20],
            "additional_ingredients": [str(x)[:80] for x in (r.get("additional_ingredients") or [])][:20],
            "steps": [str(s)[:400] for s in r["steps"]][:12],
        })
    if not clean:
        raise RecipeError("The AI returned recipes in an unexpected format. Try again.")
    return clean


def generate_recipes(ingredients, dietary=None, count=3):
    """Call Gemini. Raises RecipeError with a user-safe message and HTTP status."""
    if not ingredients:
        raise RecipeError("Select at least one ingredient.", 400)
    key = os.getenv("GEMINI_API_KEY")
    if not key:
        raise RecipeError("Gemini is not configured. Add GEMINI_API_KEY to backend/.env and restart the server.", 503)
    model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    body = {
        "contents": [{"parts": [{"text": build_prompt(ingredients, dietary or [], count)}]}],
        "generationConfig": {"temperature": 0.7, "responseMimeType": "application/json"},
    }
    try:
        resp = requests.post(GEMINI_URL.format(model=model), json=body, timeout=40,
                             headers={"x-goog-api-key": key, "Content-Type": "application/json"})
    except requests.Timeout:
        raise RecipeError("Gemini took too long to respond. Try again.", 504)
    except requests.RequestException:
        raise RecipeError("Could not reach Gemini. Check the server's internet connection.", 502)
    if resp.status_code in (400, 401, 403):
        raise RecipeError("Gemini rejected the request. Check that GEMINI_API_KEY is valid.", 502)
    if resp.status_code == 429:
        raise RecipeError("Gemini rate limit reached. Wait a moment and try again.", 429)
    if resp.status_code != 200:
        raise RecipeError(f"Gemini returned an error (HTTP {resp.status_code}).", 502)
    try:
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise RecipeError("Gemini returned an empty or blocked response. Try different ingredients.", 502)
    return parse_recipes(text)

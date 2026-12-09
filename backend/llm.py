"""Step 2 of RAG: give the model the retrieved facts and ask for a loadout."""
import json
import logging
import os

from dotenv import load_dotenv
from google import genai
from pydantic import BaseModel

from schemas import LoadoutRequest

load_dotenv()
log = logging.getLogger("loadout")
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
_client = None


class Choice(BaseModel):
    armor_class: str
    armor_passive: str
    primary: str
    secondary: str
    grenade: str
    booster: str
    stratagems: list[str]
    explanation: str


INSTRUCTIONS = """You build Helldivers 2 loadouts.
Rules:
- Choose ONLY from available_items, using the exact names.
- armor_class is light, medium or heavy. If required_armor_class is set, use it.
- armor_passive must be a passive whose "classes" include the armor_class.
- Pick one primary, one secondary, one grenade (from throwable), one booster, and exactly four different stratagems.
- At most ONE stratagem may have uses_backpack true.
- Cover every tag in must_cover_tags with at least one chosen item (light armor also covers mobility).
- If must_include_item is set, include it.
- Prefer items whose "factions" include the enemy front. Use enemy_notes to judge what suits it.
- explanation: 2 to 4 plain sentences on why these picks work together. Mention the enemy front.
Reply with JSON only."""


def client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client()  # reads GEMINI_API_KEY from the environment
    return _client


def build_prompt(req: LoadoutRequest, pool: dict, notes: str, problems: list[str]) -> str:
    slim = {slot: [{k: v for k, v in i.items() if k in ("name", "category", "tags", "ap", "uses_backpack", "factions", "classes", "destroys_spawners") and v not in ("", [], None)}
                   for i in items] for slot, items in pool.items()}
    payload = {
        "enemy_front": req.enemy,
        "enemy_notes": notes,
        "playstyle": req.playstyle,
        "required_armor_class": req.armor,
        "must_cover_tags": [g.strip().lower().replace(" ", "-") for g in req.required],
        "must_include_item": req.include or None,
        "available_items": slim,
    }
    if problems:
        payload["fix_these_problems_from_your_last_answer"] = problems
    return f"{INSTRUCTIONS}\n\n{json.dumps(payload, indent=2)}"


def ask_llm(req: LoadoutRequest, pool: dict, notes: str, problems: list[str]) -> dict:
    prompt = build_prompt(req, pool, notes, problems)
    c = client()
    if hasattr(c, "interactions"):  # current default API
        result = c.interactions.create(
            model=MODEL,
            input=prompt,
            response_format={"type": "text", "mime_type": "application/json",
                             "schema": Choice.model_json_schema()},
        )
        text = result.output_text
    else:  # older SDKs: the legacy generate_content call
        from google.genai import types
        result = c.models.generate_content(
            model=MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json",
                                               response_schema=Choice),
        )
        text = result.text
    return json.loads(text)

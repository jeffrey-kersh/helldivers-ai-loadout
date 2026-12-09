"""Loads hd2_enriched_catalog.json once at startup and turns it into one simple shape.

The catalog has no ready-made "tags", so we derive the four the app's buttons use
(anti-tank, crowd-control, mobility, team-utility) from the catalog's own fields.
Tune them in derive_tags() if the results look off.
"""
import json
import os
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", Path(__file__).resolve().parent.parent / "data"))
CATALOG_FILE = DATA_DIR / os.getenv("CATALOG_FILE", "hd2_enriched_catalog.json")

# catalog key -> internal slot name
SECTIONS = {"primaries": "primary", "secondaries": "secondary", "throwables": "throwable",
            "stratagems": "stratagem", "boosters": "booster", "armorPassives": "passive"}
SLOTS = list(SECTIONS.values())

MOBILITY_WORDS = ("movement speed", "walking speed", "sprint", "stamina", "terrain")
TEAM_WORDS = ("reinforcement", "resupply", "stocked", "extraction")
TEAM_NAMES = ("supply", "shield")
CC_TRAITS = {"incendiary", "arc", "caustic", "stun"}


def derive_tags(raw: dict, slot: str) -> list[str]:
    traits = set(raw.get("traits", []))
    ap = raw.get("armorPenetrationLevel", 0)
    text = (raw.get("description", "") or "").lower()
    name = raw["name"].lower()
    tags = set()

    if "anti-tank" in traits or ap >= 5:
        tags.add("anti-tank")

    if "anti-tank" not in tags:
        if traits & CC_TRAITS or raw.get("category") in ("Sentry", "Emplacement"):
            tags.add("crowd-control")
        elif "explosive" in traits and ap <= 4:
            tags.add("crowd-control")
        elif slot in ("primary", "secondary") and (raw.get("capacity") or 0) >= 30:
            tags.add("crowd-control")

    if (raw.get("category") == "Vehicle" or any(w in name for w in ("jump pack", "warp pack", "hover pack"))
            or any(w in text for w in MOBILITY_WORDS)):
        tags.add("mobility")

    if slot in ("stratagem", "booster"):
        if any(w in name for w in TEAM_NAMES) or any(w in text for w in TEAM_WORDS):
            tags.add("team-utility")
    return sorted(tags)


def normalize(raw: dict, slot: str) -> dict:
    return {
        "name": raw["name"],
        "slot": slot,
        "category": raw.get("category", ""),
        "tags": derive_tags(raw, slot),
        "ap": raw.get("armorPenetrationLabel"),
        "uses_backpack": bool(raw.get("isBackpack") or raw.get("requiresBackpack")),
        "destroys_spawners": bool(raw.get("canDestroySpawners")),
        "factions": [f.lower() for f in raw.get("factionAffinity", [])],
        "classes": [c.lower() for c in raw.get("availableClasses", [])],
        "description": raw.get("description", ""),
    }


def load_items() -> tuple[dict, dict]:
    raw = json.loads(CATALOG_FILE.read_text(encoding="utf-8"))
    items = {}
    for section, slot in SECTIONS.items():
        if not raw.get(section):
            raise ValueError(f"catalog is missing a non-empty '{section}' list")
        items[slot] = [normalize(r, slot) for r in raw[section]]
    return items, raw.get("metadata", {})


def load_enemies() -> dict:
    return json.loads((DATA_DIR / "enemies.json").read_text(encoding="utf-8"))


ITEMS, META = load_items()
ENEMIES = load_enemies()

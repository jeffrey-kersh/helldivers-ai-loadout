"""Step 1 of RAG: pick the items and notes that are relevant to this request."""
from data import ENEMIES, ITEMS, SLOTS
from schemas import LoadoutRequest

PLAYSTYLE_TAGS = {"swarm": {"crowd-control"}, "heavy": {"anti-tank"}, "balanced": set()}
LIMITS = {"primary": 12, "secondary": 8, "throwable": 8, "stratagem": 30, "booster": 20, "passive": 40}
CLASS_TAGS = {"light": {"mobility"}, "medium": set(), "heavy": set()}


def to_tag(label: str) -> str:
    return label.strip().lower().replace(" ", "-")


def item_exists(name: str) -> bool:
    needle = name.lower()
    return any(needle in i["name"].lower() for slot in SLOTS for i in ITEMS[slot])


def candidate_pool(req: LoadoutRequest) -> dict:
    wanted = {to_tag(g) for g in req.required}
    counter = set(ENEMIES[req.enemy]["counter_tags"])
    style = PLAYSTYLE_TAGS[req.playstyle]

    def score(item: dict) -> int:
        tags = set(item["tags"])
        return (3 * len(tags & wanted) + 2 * len(tags & counter) + len(tags & style)
                + (2 if req.enemy in item["factions"] else 0))

    pool = {}
    for slot in SLOTS:
        items = list(ITEMS[slot])
        if slot == "passive" and req.armor:
            items = [p for p in items if req.armor in p["classes"]]
        keep = sorted(items, key=score, reverse=True)[:LIMITS[slot]]
        if req.include:  # never drop the item the user asked for
            keep += [i for i in items if req.include.lower() in i["name"].lower() and i not in keep]
        pool[slot] = keep
    return pool


def enemy_notes(req: LoadoutRequest) -> str:
    return ENEMIES[req.enemy]["notes"]

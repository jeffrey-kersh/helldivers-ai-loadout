"""Step 3 of RAG: check the model's answer against the rules. The model never gets the last word."""
from retrieve import CLASS_TAGS, to_tag
from schemas import LoadoutRequest

CHOICE_SLOTS = {"primary": "primary", "secondary": "secondary", "grenade": "throwable", "booster": "booster"}


def validate(choice: dict, req: LoadoutRequest, pool: dict) -> list[str]:
    problems = []
    by_name = {slot: {i["name"]: i for i in items} for slot, items in pool.items()}
    chosen = []  # the item records the model picked

    for key, slot in CHOICE_SLOTS.items():
        item = by_name[slot].get(choice.get(key))
        if item is None:
            problems.append(f"{key} '{choice.get(key)}' is not in the available {slot} list")
        else:
            chosen.append(item)

    cls = str(choice.get("armor_class", "")).lower()
    if cls not in CLASS_TAGS:
        problems.append("armor_class must be light, medium or heavy")
    elif req.armor and cls != req.armor:
        problems.append(f"armor_class must be {req.armor}")
    passive = by_name["passive"].get(choice.get("armor_passive"))
    if passive is None:
        problems.append(f"armor_passive '{choice.get('armor_passive')}' is not in the available passives list")
    else:
        chosen.append(passive)
        if cls in CLASS_TAGS and cls not in passive["classes"]:
            problems.append(f"'{passive['name']}' is not available on {cls} armor")

    names = choice.get("stratagems") or []
    if len(names) != 4 or len(set(names)) != 4:
        problems.append("need exactly four different stratagems")
    strat = []
    for n in names:
        item = by_name["stratagem"].get(n)
        if item is None:
            problems.append(f"stratagem '{n}' is not in the available stratagems list")
        else:
            strat.append(item)
    chosen += strat
    if sum(s["uses_backpack"] for s in strat) > 1:
        problems.append("only one stratagem can use the backpack slot")

    covered = set().union(*(set(i["tags"]) for i in chosen), CLASS_TAGS.get(cls, set()))
    for g in req.required:
        if to_tag(g) not in covered:
            problems.append(f"nothing chosen covers '{to_tag(g)}'")

    if req.include:
        all_names = [i["name"].lower() for i in chosen]
        if not any(req.include.lower() in n for n in all_names):
            problems.append(f"'{req.include}' was not included")

    if not str(choice.get("explanation", "")).strip():
        problems.append("explanation is empty")
    return problems


def to_loadout(choice: dict) -> dict:
    return {
        "armor": f"{choice['armor_class'].title()} armor ({choice['armor_passive']})",
        "primary": choice["primary"], "secondary": choice["secondary"],
        "grenade": choice["grenade"], "booster": choice["booster"],
        "stratagems": choice["stratagems"], "explanation": choice["explanation"],
    }

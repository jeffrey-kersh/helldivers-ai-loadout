"""Checks that validate.py rejects broken loadouts. Never calls Gemini, so no API key is needed.

Start from a build that passes, break one thing at a time, and confirm the validator
reports that problem and nothing else.

Run from the backend folder:  python -m pytest -v
"""
import pytest

from retrieve import candidate_pool, item_exists
from schemas import LoadoutRequest
from validate import validate

# The request from our recorded demo: Illuminate, heavy targets, medium armor, crowd control.
REQUEST = {"playstyle": "heavy", "enemy": "illuminate", "armor": "medium", "required": ["Crowd control"]}

# Armor, primary, and stratagems match the demo result. The other slots are valid stand-ins.
BUILD = {
    "armor_class": "medium",
    "armor_passive": "Democracy Protects",
    "primary": "ARC-12 Blitzer",
    "secondary": "P-19 Redeemer",
    "grenade": "G-23 Stun",
    "booster": "Firebomb Hellpods",
    "stratagems": ["GL-52 De-Escalator", "EXO-51 Lumberer Exosuit", "A/ARC-3 Tesla Tower", "Eagle Napalm Airstrike"],
    "explanation": "Test explanation.",
}


def check(build_changes=None, request_changes=None):
    req = LoadoutRequest(**{**REQUEST, **(request_changes or {})})
    return validate({**BUILD, **(build_changes or {})}, req, candidate_pool(req))


def swap(*new):
    """The normal stratagems with the first few replaced."""
    return {"stratagems": [*new, *BUILD["stratagems"][len(new):]]}


def test_valid_build_passes():
    assert check() == []


def test_favorite_below_the_cutoff_is_restored_and_accepted():
    normal = candidate_pool(LoadoutRequest(**REQUEST))["stratagem"]
    assert "GR-8 Recoilless Rifle" not in [i["name"] for i in normal]
    assert check(swap("GR-8 Recoilless Rifle"), {"include": "Recoilless Rifle"}) == []


# (what is broken, changes to the build, changes to the request, the one problem expected)
BROKEN = [
    ("invented primary", {"primary": "Laser Banana"}, {},
     "primary 'Laser Banana' is not in the available primary list"),
    ("real item in the wrong slot", {"primary": "P-19 Redeemer"}, {},
     "primary 'P-19 Redeemer' is not in the available primary list"),
    ("empty slot", {"secondary": None}, {},
     "secondary 'None' is not in the available secondary list"),
    ("invented stratagem", swap("Orbital Pizza Strike"), {},
     "stratagem 'Orbital Pizza Strike' is not in the available stratagems list"),
    ("real stratagem that was not on the shortlist", swap("AC-8 Autocannon"), {},
     "stratagem 'AC-8 Autocannon' is not in the available stratagems list"),
    ("only three stratagems", {"stratagems": BUILD["stratagems"][:3]}, {},
     "need exactly four different stratagems"),
    ("same stratagem twice", swap("Eagle Napalm Airstrike"), {},
     "need exactly four different stratagems"),
    ("two backpack stratagems", swap("AX/ARC-3 K-9", "B/FLAM-80 Cremator"), {},
     "only one stratagem can use the backpack slot"),
    ("armor class the player did not ask for", {"armor_class": "light", "armor_passive": "Med-Kit"}, {},
     "armor_class must be medium"),
    ("armor class that does not exist", {"armor_class": "ultra"}, {},
     "armor_class must be light, medium or heavy"),
    ("invented armor passive", {"armor_passive": "Plot Armor"}, {},
     "armor_passive 'Plot Armor' is not in the available passives list"),
    ("passive not sold on that armor class", {"armor_class": "heavy"}, {"armor": None},
     "'Democracy Protects' is not available on heavy armor"),
    ("required capability not covered", {}, {"required": ["Team utility"]},
     "nothing chosen covers 'team-utility'"),
    ("favorite item left out", {}, {"include": "Recoilless Rifle"},
     "'Recoilless Rifle' was not included"),
    ("blank explanation", {"explanation": "   "}, {},
     "explanation is empty"),
]


@pytest.mark.parametrize("build, request_changes, problem",
                         [case[1:] for case in BROKEN], ids=[case[0] for case in BROKEN])
def test_broken_build_is_rejected(build, request_changes, problem):
    assert check(build, request_changes) == [problem]


def test_several_problems_are_all_reported():
    """The retry prompt lists every problem, so one bad answer must not hide another."""
    problems = check({"primary": "Laser Banana", "explanation": "", "stratagems": []})
    assert len(problems) == 3


def test_unknown_favorite_is_caught_before_gemini():
    assert item_exists("recoilless rifle")
    assert not item_exists("Laser Banana")

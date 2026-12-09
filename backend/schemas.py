from typing import Literal

from pydantic import BaseModel, Field


class LoadoutRequest(BaseModel):
    playstyle: Literal["swarm", "heavy", "balanced"]
    enemy: Literal["terminids", "automatons", "illuminate"]
    armor: Literal["light", "medium", "heavy"] | None = None
    required: list[str] = Field(default_factory=list, max_length=8)
    include: str = Field(default="", max_length=60)


class Loadout(BaseModel):
    armor: str
    primary: str
    secondary: str
    grenade: str
    booster: str
    stratagems: list[str]
    explanation: str

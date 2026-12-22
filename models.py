from typing import Annotated
from openenv.core.env_server.types import Action, Observation, State
from pydantic import Field

Plan = Annotated[int, Field(strict=True, ge=0, le=8)]
Seed = Annotated[int, Field(strict=True, ge=0, le=2147483647)]


class NetConfigAction(Action):
    plan: Plan = Field(description="0 finish, 8 ask, or sum of 1 data, 2 voice, 4 trunk")


class NetConfigObservation(Observation):
    request: str
    desk: str
    uplink: str
    ports: dict[str, dict]
    replacement_allowed: bool
    rules: str
    ticket: int
    score: int
    feedback: dict | None = None


class NetConfigState(State):
    score: int = 0
    finished: bool = False

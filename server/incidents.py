"""Three-stage, open-book incident drills. Read only synthetic exhibit data."""
import json
from pathlib import Path
from random import Random
from uuid import uuid4
from typing import Annotated

from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from openenv.core.env_server.interfaces import Environment
from openenv.core.env_server.types import Action, Observation
from pydantic import Field, TypeAdapter
from models import NetConfigState, Seed

HERE = Path(__file__).parent
CASES = {case["id"]: case for case in json.loads((HERE / "incidents.json").read_text(encoding="utf8"))}
STAGES = ("diagnose", "respond", "verify")


class IncidentAction(Action):
    choices: list[Annotated[int, Field(strict=True, ge=0, le=3)]] = Field(min_length=1, max_length=2)


class IncidentObservation(Observation):
    case_id: str
    site: str
    incident: str
    readings: dict[str, str]
    evidence: list[str]
    stage: str
    question: str
    options: list[str]
    select: int
    score: int
    feedback: dict | None = None


class IncidentEnvironment(Environment[IncidentAction, IncidentObservation, NetConfigState]):
    SUPPORTS_CONCURRENT_SESSIONS = True

    def __init__(self):
        super().__init__()
        self._state = NetConfigState()
        self.case = None

    @property
    def state(self):
        return self._state.model_copy(deep=True)

    def reset(self, seed=0, episode_id=None, case_id=None):
        seed = TypeAdapter(Seed).validate_python(0 if seed is None else seed)
        key = tuple(CASES)[seed % len(CASES)] if case_id is None else case_id
        if not isinstance(key, str) or key not in CASES:
            raise ValueError("Unknown case_id")
        self.case = CASES[key]
        self._state = NetConfigState(episode_id=episode_id or str(uuid4()), step_count=0)
        self.orders = []
        rng = Random(seed)
        for item in self.case["rounds"]:
            order = list(range(len(item["options"])))
            if seed:
                rng.shuffle(order)
            self.orders.append(order)
        return self.observe()

    def observe(self, feedback=None):
        c = self.case
        i = self.state.step_count
        current = c["rounds"][i] if i < 3 else None
        return IncidentObservation(
            case_id=c["id"], site=c["site"], incident=c["story"],
            readings=dict(zip(c["meters"][::2], c["meters"][1::2])),
            evidence=[x["evidence"] for x in c["rounds"][1:i+1]],
            stage=STAGES[i] if current else "complete",
            question=current["prompt"] if current else "",
            options=[current["options"][j] for j in self.orders[i]] if current else [],
            select=len(current["answer"]) if current else 0, score=self.state.score,
            feedback=feedback, done=i == 3, reward=feedback["reward"] if feedback else 0)

    def step(self, action: IncidentAction, seed=None, case_id=None, history=None):
        if self.case is None and seed is not None:
            if history is not None and (not isinstance(history, list) or len(history) > 2):
                raise ValueError("Invalid history")
            self.reset(seed=seed, case_id=case_id)
            for values in history or []:
                self.step(IncidentAction(choices=values))
        if self.case is None or self.state.finished:
            raise ValueError("Reset required")
        i = self.state.step_count
        item = self.case["rounds"][i]
        choices = action.choices
        if len(set(choices)) != len(choices) or max(choices) >= len(item["options"]):
            raise ValueError("Invalid choice indices")
        correct = [j for j, k in enumerate(self.orders[i]) if k in item["answer"]]
        reward = int(sorted(choices) == correct)
        self._state.step_count += 1
        self._state.score += reward
        self._state.finished = self._state.step_count == 3
        return self.observe(dict(expected=correct, reward=reward, explanation=item["why"]))


class IncidentClient(EnvClient[IncidentAction, IncidentObservation, NetConfigState]):
    def _step_payload(self, action):
        return {"choices": action.choices}

    def _parse_result(self, payload):
        obs = IncidentObservation.model_validate({**payload["observation"],
                "done": payload["done"], "reward": payload.get("reward")})
        return StepResult(observation=obs, reward=obs.reward, done=obs.done)

    def _parse_state(self, payload):
        return NetConfigState.model_validate(payload)


def dashboard():
    template = (HERE / "dispatch.html").read_text(encoding="utf8")
    return template.replace("/*SCENARIOS*/[]", json.dumps(list(CASES.values())).replace("</", "<\\/"))

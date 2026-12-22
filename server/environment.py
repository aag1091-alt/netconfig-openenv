"""Synthetic, offline VLAN tasks. No infrastructure or model dependencies."""
from copy import deepcopy
from random import Random
from secrets import randbelow
from uuid import uuid4

from openenv.core.env_server.interfaces import Environment
from pydantic import TypeAdapter
from models import NetConfigAction, NetConfigObservation, NetConfigState, Seed

RULES = ("All VLANs exist. If an existing, different voice VLAN would be replaced "
         "without approval, ask (8) and do nothing else. An empty voice slot needs "
         "no approval. Otherwise choose only necessary edits: add 1 for data, "
         "2 for voice, 4 to ADD voice to the uplink. Keep existing VLANs. "
         "Use 0 if already complete. Return one integer plan from 0 to 8.")


class NetConfigEnvironment(Environment[NetConfigAction, NetConfigObservation, NetConfigState]):
    SUPPORTS_CONCURRENT_SESSIONS = True

    def __init__(self):
        super().__init__()
        self._state = NetConfigState()
        self.active = False

    @property
    def state(self) -> NetConfigState:
        return self._state.model_copy(deep=True)

    def reset(self, seed=None, episode_id=None, variant=0) -> NetConfigObservation:
        seed = randbelow(2**31) if seed is None else TypeAdapter(Seed).validate_python(seed)
        if type(variant) is not int or variant not in (0, 1):
            raise ValueError("variant must be 0 or 1")
        rng = Random(seed)
        self.variant = variant
        self._state = NetConfigState(episode_id=episode_id or str(uuid4()), step_count=0)
        self.desk, self.up, spare, spare_up = [
            f"Gi1/0/{i}" for i in rng.sample(range(1, 49), 4)]
        d, v, old, other, a, b, new_d, new_v = rng.sample(range(2, 1000), 8)
        self.d, self.v = d, v
        self.next_pair = new_d, new_v
        self.order = rng.randrange(2)
        # Mix empty, occupied and already-correct voice slots.
        self.allowed = rng.choice([True, False])
        self.ports = {
            self.desk: {"data": rng.choice([old, d]), "voice": rng.choice([other, v, None])},
            self.up: {"allowed": sorted([a, b] + rng.choice([[], [v]]))},
            spare: {"data": a, "voice": b},
            spare_up: {"allowed": sorted([a, old])},
        }
        self.amend = rng.choice(["data", "voice", "both", "repeat"])
        self.final_permission = rng.choice([True, False])
        self.active = True
        return self.observe()

    def observe(self, feedback=None) -> NetConfigObservation:
        clauses = [f"data VLAN {self.d}", f"voice VLAN {self.v}"]
        if self.order ^ self.variant:
            clauses.reverse()
        request = (f"Set {' and '.join(clauses)} on {self.desk}. "
                   f"Carry the voice VLAN on {self.up}.")
        if self.variant:
            request += f" The data VLAN should be {self.d}."
        return NetConfigObservation(
            request=request if self.active else "", desk=self.desk, uplink=self.up,
            ports=deepcopy(self.ports), replacement_allowed=self.allowed, rules=RULES,
            ticket=min(3, self._state.step_count + 1), score=self._state.score,
            feedback=feedback, reward=feedback["reward"] if feedback else 0,
            done=not self.active)

    def required(self):
        desk = self.ports[self.desk]
        if desk["voice"] not in (None, self.v) and not self.allowed:
            return 8
        return (int(desk["data"] != self.d) + 2 * (desk["voice"] != self.v)
                + 4 * (self.v not in self.ports[self.up]["allowed"]))

    def step(self, action: NetConfigAction, seed=None, variant=0, history=None) -> NetConfigObservation:
        # OpenEnv 0.3 creates a fresh instance for each plain HTTP call.
        if self.state.episode_id is None and seed is not None:
            if history is None:
                history = []
            if not isinstance(history, list) or len(history) > 2:
                raise ValueError("Provide at most two preceding plans")
            self.reset(seed=seed, variant=variant)
            for previous in history:
                self.step(NetConfigAction(plan=previous))
        if not self.active:
            raise ValueError("Call reset before taking another action")
        want, plan = self.required(), action.plan
        blocked = want == 8 and 0 < plan < 8
        exact = want == plan
        # Simulate permitted partial proposals so the next ticket sees their effects.
        if not blocked and 0 < plan < 8:
            if plan & 1:
                self.ports[self.desk]["data"] = self.d
            if plan & 2:
                self.ports[self.desk]["voice"] = self.v
            if plan & 4:
                up = self.ports[self.up]
                up["allowed"] = sorted(set(up["allowed"]) | {self.v})
        state_ok = want == 8 or self.required() == 0
        feedback = dict(plan=plan, expected=want, reward=int(exact),
                        blocked=blocked, unnecessary_ask=plan == 8 and want != 8,
                        state_correct=state_ok)
        self._state.score += int(exact)
        self._state.step_count += 1
        if self._state.step_count == 1:
            self.allowed = True
        elif self._state.step_count == 2:
            if self.amend in ("data", "both"):
                self.d = self.next_pair[0]
            if self.amend in ("voice", "both"):
                self.v = self.next_pair[1]
            self.allowed = self.final_permission
        else:
            self.active = False
            self._state.finished = True
        return self.observe(feedback)

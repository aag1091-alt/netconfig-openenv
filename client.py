from openenv.core import EnvClient
from openenv.core.client_types import StepResult
from models import NetConfigAction, NetConfigObservation, NetConfigState


class NetConfigEnv(EnvClient[NetConfigAction, NetConfigObservation, NetConfigState]):
    def _step_payload(self, action):
        return {"plan": action.plan}

    def _parse_result(self, payload):
        fields = dict(payload["observation"])
        fields.update(done=payload["done"], reward=payload.get("reward"))
        obs = NetConfigObservation.model_validate(fields)
        return StepResult(observation=obs, reward=obs.reward, done=obs.done)

    def _parse_state(self, payload):
        return NetConfigState.model_validate(payload)

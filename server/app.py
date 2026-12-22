from pathlib import Path
from typing import Annotated

from fastapi.responses import HTMLResponse, JSONResponse
from openenv.core.env_server.http_server import create_fastapi_app
from pydantic import BaseModel, ConfigDict, Field

from models import NetConfigAction, NetConfigObservation, Plan, Seed
from server.environment import NetConfigEnvironment
from server.incidents import IncidentAction, IncidentEnvironment, IncidentObservation, dashboard

app = create_fastapi_app(NetConfigEnvironment, NetConfigAction, NetConfigObservation,
                         max_concurrent_envs=24)
app.title = "NetConfig • OpenEnv"


@app.exception_handler(ValueError)
async def invalid_input(request, exc):
    return JSONResponse(status_code=422, content={"detail": "Check seed, variant and plan history. For HTTP use /play or pass seed with /step."})


class Replay(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seed: Seed
    variant: Annotated[int, Field(strict=True, ge=0, le=1)] = 0
    plans: list[Plan] = Field(default_factory=list, max_length=3)


@app.post("/play")
def play(game: Replay) -> NetConfigObservation:
    """Stateless replay for browser and HTTP clients, up to three plans."""
    env = NetConfigEnvironment()
    result = env.reset(seed=game.seed, variant=game.variant)
    for plan in game.plans:
        result = env.step(NetConfigAction(plan=plan))
    return result


@app.get("/", response_class=HTMLResponse)
def home():
    return dashboard()


incident_app = create_fastapi_app(IncidentEnvironment, IncidentAction, IncidentObservation,
                                  max_concurrent_envs=24)
incident_app.add_exception_handler(ValueError, invalid_input)
app.mount("/incidents", incident_app)


@app.get("/vlan.html", response_class=HTMLResponse)
def vlan():
    return Path(__file__).with_name("index.html").read_text(encoding="utf8")


def main():
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=7860)


if __name__ == "__main__":
    main()

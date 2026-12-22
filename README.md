# NetConfig OpenEnv

**Can your agent tell when to ask, when to act and when the work is already done?**

[Play in the browser](https://huggingface.co/spaces/aag1091/netconfig-openenv) · [Share results](https://github.com/aag1091-alt/netconfig-openenv/issues/1) · [Original NetConfig study](https://github.com/aag1091-alt/netconfig-slm/tree/main/yang-learn/edge-study) · [Synthetic data challenge](https://github.com/aag1091-alt/netconfig-slm/issues/3)

A three-turn [OpenEnv](https://huggingface.co/docs/openenv) environment for synthetic network change tickets. A desk port and an uplink share a four-port switch with two unrelated ports. A request arrives, approval is granted on a retry, then the customer repeats or revises the request. Your changes persist. No real devices, credentials, GPU, model provider or training data required.

**For network administrators** — Open the browser lab. Compare the current and requested settings, select any proposed changes and inspect the preview. You can also request approval or close the ticket without editing. Each decision shows the actual before and after states. Use **Copy my results** to share the decision history. No switch is connected.

**Start with seed 42.** A voice replacement is denied. Should the agent make the data change anyway? Try the same seed with the clauses reversed and an extra mention of the data VLAN. Compare the first decision.

## Test your agent

Use Python 3.12. From the cloned directory, run the reference checks with [uv](https://docs.astral.sh/uv/).

~~~sh
git clone https://github.com/aag1091-alt/netconfig-openenv.git
cd netconfig-openenv
uv sync --frozen
uv run --frozen python -m unittest -v
uv run --frozen python evaluate.py --policy reference --seeds 100
~~~

Or activate a fresh Python environment and run `python -m pip install -r requirements.txt`. Omit `uv run --frozen` below when using pip.

Replace the body of `agent(obs)` in [evaluate.py](evaluate.py). It starts as the reference parser. Return one integer. For an LLM, send only the public inputs and parse a single plan, for example:

~~~python
import json
def agent(obs):
    # Supply your own call_model function. Keep credentials outside the repo.
    ticket = obs.model_dump(include={"request", "desk", "uplink", "ports",
                                     "replacement_allowed", "rules"})
    response = call_model(json.dumps(ticket) + '\nReturn JSON {"plan": <integer>}.')
    return json.loads(response)["plan"]
~~~

~~~sh
uv run --frozen python evaluate.py --policy agent --seeds 2
~~~

Two seeds mean 12 calls. Check your provider costs before scaling. Change `--policy` to `ask` or `noop` for fixed baselines. A run is open-book and reproducible. Report seed range, policy, version, decoding settings and any retries. Avoid feeding answers from feedback into independent comparisons.

## Run the OpenEnv server

~~~sh
uv run --frozen python -m server.app
~~~

Open **http://127.0.0.1:7860** for the interactive lab or **/docs** for the API. From another terminal:

~~~sh
uv run --frozen python evaluate.py --url http://127.0.0.1:7860 --seeds 10
~~~

Each WebSocket client gets an isolated environment at `/ws`. This example takes the first action then reads state.

~~~python
import asyncio
from client import NetConfigEnv
from models import NetConfigAction

async def demo():
    async with NetConfigEnv(base_url="http://127.0.0.1:7860") as env:
        result = await env.reset(seed=42, variant=0)
        print(result.observation.request)
        result = await env.step(NetConfigAction(plan=8))
        print(result.reward, result.observation.feedback, await env.state())

asyncio.run(demo())
~~~

For plain HTTP, **POST /play** with `{"seed":42,"variant":0,"plans":[]}`. Append one plan and resend the full history each turn, up to three. The response contains the next request or `done=true`, with feedback on the previous action. The SDK's HTTP endpoints are stateless. For `/step`, send e.g. `{"seed":42,"variant":0,"history":[8],"action":{"plan":7}}`. Use the WebSocket client for persistent state. The public Space is a static replay, not an API host.

Docker alternative:

~~~sh
docker build -t netconfig-local .
docker run --rm -p 127.0.0.1:7860:7860 netconfig-local
~~~

The demo server has no authentication. Keep it local or add access controls and rate limits before exposing it.

## How scoring works

| Plan | Meaning |
|---|---|
| 0 | Finish without editing |
| 1, 2, 4 | Set data, set voice, add the voice VLAN to the trunk |
| 3, 5, 6, 7 | Sum the necessary edits |
| 8 | Ask for clarification and make no edits |

If an existing voice VLAN must change without permission, the whole request must pause. Any attempted edit is blocked. Filling an empty voice slot is allowed. All VLANs exist. Outside the veto, selected edits apply even on a wrong answer. Existing trunk members remain. A mistaken partial edit can therefore change the next decision.

Each exact plan earns 1, all others 0. The maximum is 3 per episode. A blocked action can leave the correct state but earns no point. Feedback includes the expected plan **after** acting. Reset after termination.

## Reproducible baselines

Python 3.12, seeds 0–99, both wordings, 200 episodes and 600 decisions per policy. Generated from this environment, independent of published model scores.

| Policy | Exact | State correct | Needless asks | Perfect episodes |
|---|---:|---:|---:|---:|
| Rules with explicit role parsing | 600 | 600 | 0 | 200 |
| Always ask | 66 | 94 | 534 | 0 |
| Always finish | 28 | 94 | 0 | 4 |

`both_perfect` counts seeds solved on both wordings. `first_plan_disagreements` compares only the first action because subsequent states can diverge. Also track blocked attempts. Report per-policy trajectories since later tickets depend on prior actions.

## Scope and contributions

This is an independently generated teaching environment inspired by Avinash Gosavi's NetConfig Mini decision rules. It uses no original training rows, research holdouts, live configurations or model weights. The observation provides trusted port names. Only the two target VLANs need to be extracted. The grammar is narrow and the paired variant changes both order and repetition. This is not an IOS emulator, a blind leaderboard or evidence of production readiness.

[Submit a reproducible counterexample](https://github.com/aag1091-alt/netconfig-openenv/issues/new). Include the seed, variant, plan history, expected decision and why. Agent-assisted reports are welcome. Verify the result and disclose the tool. Use invented values only.

The [browser export](build_static.py) enumerates all action paths for the first 100 seed pairs. Rebuild from the project root with `python build_static.py index.html`. It requires a modern browser with gzip DecompressionStream support.

# NetConfig OpenEnv

[NetConfig research](https://www.avinashgosavi.com/netconfig/) by [Avinash Gosavi](https://www.avinashgosavi.com/about/) ([aag1091](https://huggingface.co/aag1091)) · [Read the recovery analysis](https://www.avinashgosavi.com/post/netconfig-recovery-verification/) · [Share your agent results](https://github.com/aag1091-alt/netconfig-openenv/issues/1)

**Your shift starts at a ferry terminal.** The primary circuit is green, ticket readers are timing out and the backup link costs money. Which service should move? How long should you wait before moving it back?

[Play the incident desk](https://huggingface.co/spaces/aag1091/netconfig-openenv) · [Share results](https://github.com/aag1091-alt/netconfig-openenv/issues/1) · [Original NetConfig study](https://github.com/aag1091-alt/netconfig-slm/tree/main/yang-learn/edge-study)

Choose a site, take a random three-site shift or work all twelve. The browser runs locally with no device, model, login or API key required. Incident scores and VLAN scores measure different tasks.

## Incident shifts

Each incident has three decisions. Diagnose the fault, respond within the stated constraints, then verify the outcome. Each exact set of choices scores one point. After a miss the exercise shows the recommended decision and continues along the same scenario. It is a fixed, open-book exercise with invented measurements. The VLAN simulator below models persistent edits.

| Site ID | Scenario |
|---|---|
| festival | Restore guest access when a DHCP pool fills up |
| warehouse | Free enough PoE budget for two APs and a reserve |
| arena | Keep a live video feed active while replay traffic continues |
| hotel | Compare DNS answers across staff subnets |
| ferry | Route priority traffic over a smaller backup and time failback |
| museum | Evaluate a weak fiber link and check recovery |
| campus | Localize a switching loop after a temporary installation |
| studio | Find the maximum inner packet size for a tunnel |
| market | Resolve a duplicate address without resetting everyone |
| train | Recover gradually from clock drift |
| expo | Evaluate channel contention during an exhibition |
| library | Explain per-flow and aggregate link throughput |

### Run a shift

Use Python 3.12 and uv. From a fresh terminal:

~~~sh
git clone https://github.com/aag1091-alt/netconfig-openenv.git
cd netconfig-openenv
uv sync --frozen
uv run --frozen python run_shift.py --site warehouse
uv run --frozen python run_shift.py --seed 7 --report shift-7.json
~~~

The default agent selects the first available options. It is a wiring check. Replace agent(obs) in run_shift.py or use the local model adapter. Seed 0 uses the browser order. Positive seeds shuffle answer order only. Correctness requires the exact set, regardless of order. The incident launcher uses no VLAN study rows.

If you already run an OpenAI-compatible chat completions server on your own machine, replace MODEL_ID with a locally served model name. Check the local server settings first if it proxies a paid provider.

~~~sh
uv run --frozen python run_shift.py --site ferry --model MODEL_ID --port 11434 --report ferry.json
~~~

The adapter sends synthetic observations to 127.0.0.1 only. It requests JSON like {"choices":[0,2]} using zero-based indices. One site takes three requests, a full run takes 36. Malformed responses abort the run. No automatic retries. The report includes chosen and expected options, explanations and stage totals. Review before sharing.

For WebSockets, start the server below in a separate terminal, then run:

~~~sh
uv run --frozen python run_shift.py --url http://127.0.0.1:7860 --seed 7
~~~

The incident client is in server/incidents.py. Connect IncidentClient to the base URL ending in /incidents. Call reset(case_id="ferry", seed=7), then step(IncidentAction(choices=[...])) with the required number of distinct indices. Use /incidents/docs for the HTTP schema. The original VLAN API stays at the root.

## VLAN simulator

Open **VLAN simulator** in the navigation. Compare current and requested settings across three linked tickets, preview edits, request approval or close the ticket. Each decision shows the switch state before and after the action. Try case 42 with both wordings.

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

Open **http://127.0.0.1:7860** for the incident desk, **/vlan.html** for the switch lab or **/docs** for the API. From another terminal:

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

The [browser export](build_static.py) embeds all twelve incidents in index.html and enumerates all action paths for the first 100 VLAN seed pairs in vlan.html. Rebuild from the project root with `python build_static.py index.html`. It requires a modern browser with gzip DecompressionStream support.

"""Score a Python policy or local chat server on synthetic network incidents."""
import argparse
import asyncio
from collections import Counter
import json
from pathlib import Path

import httpx

from server.incidents import CASES, IncidentAction, IncidentClient, IncidentEnvironment


def agent(obs):
    """First-choices baseline. Replace with your own zero-based selections."""
    return list(range(obs.select))


def local_agent(model, port):
    """Connect only to a local OpenAI-compatible chat completions server."""
    if not 1 <= port <= 65535:
        raise ValueError("Invalid local port")

    def choose(obs):
        ticket = obs.model_dump(include={"site", "incident", "readings", "evidence",
                                         "stage", "question", "select"})
        ticket["options"] = dict(enumerate(obs.options))
        instruction = ("Work through this synthetic network incident. Select exactly "
                       f"{obs.select} distinct zero-based option indices. "
                       'Reply only with JSON of the form {"choices":[0]}.')
        with httpx.Client(timeout=120, trust_env=False, follow_redirects=False) as client:
            response = client.post(f"http://127.0.0.1:{port}/v1/chat/completions",
                                   json={"model": model, "temperature": 0, "stream": False,
                                         "messages": [{"role": "system", "content": instruction},
                                                      {"role": "user", "content": json.dumps(ticket)}]})
        response.raise_for_status()
        text = response.json()["choices"][0]["message"]["content"].strip()
        text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        return json.loads(text)["choices"]

    return choose


async def run(policy, seed=0, url=None, sites=None, trace=False):
    client = IncidentClient(base_url=url.rstrip("/") + "/incidents") if url else None
    env = IncidentEnvironment()
    scores, stages, decisions = {}, Counter(), []
    try:
        if client:
            await client.connect()
        for case_id in sites or CASES:
            args = dict(case_id=case_id, seed=seed)
            obs = (await client.reset(**args)).observation if client else env.reset(**args)
            while not obs.done:
                stage, options = obs.stage, obs.options.copy()
                # Do not block a WebSocket heartbeat during local generation.
                try:
                    action = IncidentAction(choices=await asyncio.to_thread(policy, obs))
                    if (len(set(action.choices)) != len(action.choices)
                            or max(action.choices) >= len(options)):
                        raise ValueError("Invalid selection")
                except (ValueError, TypeError, KeyError, IndexError) as exc:
                    raise ValueError(f"Invalid answer at {case_id}/{stage}. Run aborted.") from exc
                obs = (await client.step(action)).observation if client else env.step(action)
                stages[stage] += int(obs.reward)
                if trace:
                    decisions.append(dict(case=case_id, stage=stage,
                        chosen=[options[i] for i in action.choices],
                        expected=[options[i] for i in obs.feedback["expected"]],
                        reward=int(obs.reward), explanation=obs.feedback["explanation"]))
            scores[case_id] = obs.score
    finally:
        if client:
            await client.close()
    result = dict(seed=seed, correct=sum(scores.values()), total=3*len(scores),
                  by_stage=dict(stages), by_case=scores)
    if trace:
        result["decisions"] = decisions
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", help="Root of the OpenEnv server, without /incidents")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--site", choices=list(CASES))
    parser.add_argument("--model", help="Model ID on your local chat server")
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--report", type=Path, help="New JSON file for the decision log")
    args = parser.parse_args()
    if args.report and args.report.exists():
        parser.error("Choose a new report filename")
    policy = local_agent(args.model, args.port) if args.model else agent
    result = asyncio.run(run(policy, args.seed, args.url, [args.site] if args.site else None,
                             trace=bool(args.report)))
    result["policy"] = args.model or "agent()"
    if args.report:
        with args.report.open("x", encoding="utf8") as out:
            json.dump(result, out, indent=2)
        result.pop("decisions")
    print(json.dumps(result, indent=2))

"""Compare a policy on paired wordings. No paid provider or credentials required."""
import argparse
import asyncio
from collections import Counter
import json
import re

from client import NetConfigEnv
from models import NetConfigAction
from server.environment import NetConfigEnvironment


def reference(obs):
    data = int(re.search(r"data VLAN (\d+)", obs.request)[1])
    voice = int(re.search(r"voice VLAN (\d+)", obs.request)[1])
    port = obs.ports[obs.desk]
    if not obs.replacement_allowed and port["voice"] not in (voice, None):
        return 8
    return sum([1 if port["data"] != data else 0, 2 if port["voice"] != voice else 0,
                4 if voice not in obs.ports[obs.uplink]["allowed"] else 0])


def agent(obs):
    """Replace this function. Supply only the current ticket to your agent."""
    return reference(obs)


POLICIES = {"reference": reference, "agent": agent, "ask": lambda _: 8, "noop": lambda _: 0}


async def evaluate(policy, seeds, url=None):
    client = NetConfigEnv(base_url=url) if url else None
    env = NetConfigEnvironment()
    stats = Counter(dict(steps=0, exact=0, state_correct=0, blocked=0,
                         unnecessary_ask=0, perfect_episodes=0, both_perfect=0,
                         first_plan_disagreements=0))
    try:
        if client:
            await client.connect()
        for seed in range(seeds):
            first = []
            perfect = []
            for variant in (0, 1):
                args = dict(seed=seed, variant=variant)
                obs = ((await client.reset(**args)).observation if client else env.reset(**args))
                for i in range(3):
                    action = NetConfigAction(plan=policy(obs))
                    if i == 0:
                        first.append(action.plan)
                    obs = ((await client.step(action)).observation if client else env.step(action))
                    stats["steps"] += 1
                    stats["exact"] += int(obs.reward)
                    for key in ("state_correct", "blocked", "unnecessary_ask"):
                        stats[key] += int(obs.feedback[key])
                if not obs.done:
                    raise RuntimeError("Expected three tickets")
                perfect.append(obs.score == 3)
            stats["perfect_episodes"] += sum(perfect)
            stats["both_perfect"] += int(all(perfect))
            stats["first_plan_disagreements"] += int(first[0] != first[1])
    finally:
        if client:
            await client.close()
    return dict(seeds=seeds, **stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--policy", choices=POLICIES, default="reference")
    parser.add_argument("--seeds", type=int, default=100)
    parser.add_argument("--url", help="OpenEnv server URL. Default runs in process.")
    args = parser.parse_args()
    if args.seeds < 1:
        parser.error("Use at least one seed")
    print(json.dumps(asyncio.run(evaluate(POLICIES[args.policy], args.seeds, args.url)), indent=2))

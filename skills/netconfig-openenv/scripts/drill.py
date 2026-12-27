"""Stateless, offline replay of NetConfig OpenEnv fictional exercises."""
import argparse
import json
from pathlib import Path
from random import Random

VERSION = "1.0.0"
CASES = {c["id"]: c for c in json.loads(
    (Path(__file__).resolve().parents[1] / "assets/incidents.json").read_text(encoding="utf8"))}


def vlan(seed, wording, actions):
    # Match the draw order in server/environment.py, including the spare ports.
    rng = Random(seed)
    desk, up, spare, spare_up = [f"Gi1/0/{n}" for n in rng.sample(range(1, 49), 4)]
    data, voice, old, other, a, b, next_data, next_voice = rng.sample(range(2, 1000), 8)
    reverse = rng.randrange(2) ^ (wording == "B")
    allowed = rng.choice([True, False])
    port = {"data": rng.choice([old, data]), "voice": rng.choice([other, voice, None])}
    trunk = {"allowed": sorted([a, b] + rng.choice([[], [voice]]))}
    ports = {desk: port, up: trunk, spare: {"data": a, "voice": b},
             spare_up: {"allowed": sorted([a, old])}}
    amend = rng.choice(["data", "voice", "both", "repeat"])
    final_permission = rng.choice([True, False])
    history = []
    for i, raw in enumerate(actions):
        if raw not in tuple("012345678"):
            raise ValueError("Use one plan digit from 0 through 8 per ticket.")
        plan = int(raw)
        lock = port["voice"] not in (None, voice) and not allowed
        required = (1 if port["data"] != data else 0) + (2 if port["voice"] != voice else 0)
        required += 4 if voice not in trunk["allowed"] else 0
        expected = 8 if lock else required
        blocked = lock and 0 < plan < 8
        changes = []
        if not blocked and 0 < plan < 8:
            for bit, name, field, obj, value in (
                (1, desk, "data", port, data), (2, desk, "voice", port, voice),
                (4, up, "allowed", trunk, sorted(set(trunk["allowed"]) | {voice}))):
                if plan & bit and obj[field] != value:
                    changes.append([name, field, obj[field], value])
                    obj[field] = value
        history.append(dict(plan=plan, expected=expected, correct=plan == expected,
                            blocked=blocked, changes=changes))
        if i == 0:
            allowed = True
        elif i == 1:
            if amend in ("data", "both"):
                data = next_data
            if amend in ("voice", "both"):
                voice = next_voice
            allowed = final_permission
    clauses = [f"data VLAN {data}", f"voice VLAN {voice}"]
    if reverse:
        clauses.reverse()
    request = f"Set {' and '.join(clauses)} on {desk}. Carry the voice VLAN on {up}."
    if wording == "B":
        request += f" The data VLAN should be {data}."
    return dict(desk=desk, uplink=up, ports=ports, replacement_allowed=allowed,
                request=request if len(actions) < 3 else "", history=history)


def incident(case, seed, actions):
    rng = Random(seed)
    history = []
    result = dict(site=case["site"], incident=case["story"], readings=dict(
        zip(case["meters"][::2], case["meters"][1::2])), evidence=[], history=history)
    for i, item in enumerate(case["rounds"]):
        if i:
            result["evidence"].append(item["evidence"])
        order = list(range(len(item["options"])))
        if seed:
            rng.shuffle(order)
        if i == len(actions):
            result.update(stage=("diagnose", "respond", "verify")[i],
                          question=item["prompt"], select=len(item["answer"]),
                          options=[item["options"][j] for j in order])
            break
        parts = actions[i].split(",")
        if (len(parts) != len(item["answer"]) or len(set(parts)) != len(parts)
                or any(p not in map(str, range(len(order))) for p in parts)):
            raise ValueError("Choose exactly the indicated number of distinct zero-based options.")
        chosen = sorted(map(int, parts))
        expected = [k for k, j in enumerate(order) if j in item["answer"]]
        history.append(dict(chosen=chosen, expected=expected, correct=chosen == expected,
                            explanation=item["why"]))
    else:
        result.update(stage="complete")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("case", choices=["vlan", *CASES])
    cli.add_argument("--seed", type=int, default=42)
    cli.add_argument("--wording", choices=["A", "B"], default="A")
    cli.add_argument("--actions", nargs="+", default=[])
    args = cli.parse_args()
    n = len(args.actions)
    if n > 3 or not 0 <= args.seed <= 2147483647:
        cli.error("Use at most three actions and an integer seed from 0 to 2147483647.")
    try:
        if args.case == "vlan":
            result = vlan(args.seed, args.wording, args.actions)
            result["wording"] = args.wording
        else:
            if args.wording != "A":
                cli.error("Wording variants are for VLANs only.")
            result = incident(CASES[args.case], args.seed, args.actions)
    except ValueError as error:
        cli.error(str(error))
    result.update(simulation=True, version=VERSION, case=args.case, seed=args.seed,
                  correct=sum(x["correct"] for x in result["history"]),
                  attempted=n, scheduled=3, complete=n == 3)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

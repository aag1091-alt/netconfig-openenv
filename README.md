# NetConfig OpenEnv

[NetConfig research](https://www.avinashgosavi.com/netconfig/) by [Avinash Gosavi](https://www.avinashgosavi.com/about/) ([aag1091](https://huggingface.co/aag1091)) · [Read the recovery analysis](https://www.avinashgosavi.com/post/netconfig-recovery-verification/) · [Share your agent results](https://github.com/aag1091-alt/netconfig-openenv/issues/1)

[Play in your browser](https://huggingface.co/spaces/aag1091/netconfig-openenv) or run an agent locally. All examples use invented measurements and simulated equipment.

## Incident shifts

A ferry terminal has a working link but its ticket readers keep timing out. Diagnose the fault, choose a response and verify recovery. Try one of twelve sites or take a mixed shift. Each correct decision earns one point. After a miss the exercise continues from the recommended answer.

## VLAN simulator

Try case 42 in the browser. Three tickets share one switch. Your choices change the next ticket's starting state. If replacing a voice VLAN needs permission, ask first and leave the switch unchanged. Incident and VLAN scores are separate.

## Run locally

Use Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root, run

```sh
uv sync --frozen
uv run --frozen python run_shift.py --site warehouse
uv run --frozen python evaluate.py --policy reference --seeds 100
```

The first exercise uses an agent that picks the first options. The second evaluates a rule-based VLAN policy. Replace `agent(obs)` in [run_shift.py](run_shift.py) or [evaluate.py](evaluate.py) to test your agent.

Read the [full guide](GUIDE.md) for scoring, the Python API, the local server and baseline results. The browser demo uses static examples. Keep the unauthenticated server local. Share only synthetic examples in [agent reports](https://github.com/aag1091-alt/netconfig-openenv/issues/1).

## Related results for NetConfig YANG · Inkling 2 Mini

Each NetConfig YANG adapter answered the same 648 public cases in Stateful Bench v0.2.0. Each column shows the percentage of cases passed. **Bold** marks the best score in that column.

| Checkpoint | YANG (300) | Conflicts (148) | Reconciliation (96) | Composition (104) |
|---|---:|---:|---:|---:|
| v71 | **94.3%** | 11.5% | 33.3% | 46.2% |
| v98 | 86.0% | **41.9%** | **53.1%** | 83.7% |
| v143 | 89.3% | 3.4% | 49.0% | **89.4%** |
| v247-control† | 92.7% | 18.9% | 16.7% | 20.2% |
| v247-blend† | 91.0% | 13.5% | 0.0% | 23.1% |
| v270 | 83.3% | 7.4% | 7.3% | 72.1% |
| v371† | 83.7% | 6.8% | 40.6% | 70.2% |

† We matched these three names using Tinker timestamps, training order and upload dates. Their weight hashes were not verified.

v71 led on YANG. v98 led on exact conflict detection and reconciliation. v143 led on composition. All seven missed every one of the 32 reconciliation cases that required edits.

[Results and method](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/main/results/inkling-648/REPORT.md) · [Score table CSV](https://github.com/aag1091-alt/netconfig-stateful-bench/blob/main/results/inkling-648/comparison.csv)

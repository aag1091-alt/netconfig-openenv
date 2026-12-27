# NetConfig OpenEnv

[NetConfig research](https://www.avinashgosavi.com/netconfig/) by [Avinash Gosavi](https://www.avinashgosavi.com/about/) ([aag1091](https://huggingface.co/aag1091)) · [Read the recovery analysis](https://www.avinashgosavi.com/post/netconfig-recovery-verification/) · [Share your agent results](https://github.com/aag1091-alt/netconfig-openenv/issues/1)

[Play in your browser](https://huggingface.co/spaces/aag1091/netconfig-openenv) or run an agent locally. All examples use invented measurements and simulated equipment.

## Install the NetConfig agent skill

Try the free [NetConfig OpenEnv skill](skills/netconfig-openenv/SKILL.md) in a compatible coding agent.

```sh
npx skills add aag1091-alt/netconfig-openenv --skill netconfig-openenv
```

The [MIT license](skills/netconfig-openenv/LICENSE) covers the skill folder, including its bundled fictional scenarios. [Find it on Skills.sh](https://skills.sh/aag1091-alt/netconfig-openenv/netconfig-openenv).

Ask your agent to **coach me through VLAN case 42 without revealing the answers** or **take the ferry outage drill and explain how you verified recovery**. There are 12 incident scenarios and a three-ticket fictional switch. Only exact decisions earn points.

For a free, fully local exercise without an agent, open the skill folder and run either command with Python 3.10 or newer.

```sh
python -I -S -B scripts/drill.py vlan --seed 42
python -I -S -B scripts/drill.py ferry --seed 42
```

Append one decision at a time with `--actions`, retaining previous decisions. See [the skill instructions](skills/netconfig-openenv/SKILL.md) for the action format. The exercises use no model, API key, server or device access. An agent you choose to use may have its own costs. The Skills CLI records aggregate installs by default. [CLI privacy options](https://skills.sh/docs/faq).

## Optional model trial

The drills above replay synthetic decisions with rules. To generate new model drafts, use the separate [Mini v12 5M benchmark](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12). It combines learned decisions with deterministic processing. It does not operate a switch.

**Before disconnecting** prepare Python 3.12 with torch, tokenizers and safetensors. The scoring environment's Python patch, package versions and transitive dependencies are unpinned. Get score.py, suite.py and run.py from [Mini Tasks v2](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/v2). Use the [v12 manifest](https://github.com/aag1091-alt/netconfig-slm/blob/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12/release.json) to download mini-runner-v12.zip and mini-5M-v12.zip and verify both SHA-256 values. Extract both into one empty runner directory beside the three scripts. Check for runner/engine.py, runner/vocab.json, runner/mini-index.json and runner/12-5M/model.json.

**Offline** start in the scripts directory with unused output filenames. Run each command only if the preceding one succeeded.

```sh
python -B score.py export requests.jsonl
python -B run.py runner 5M requests.jsonl answers.jsonl
python -B score.py score answers.jsonl
```

**Accept a score only if the scorer exits with code 0 and its JSON contains an empty `errors` object (`{}`).** A perfect-looking total can accompany exit 2. Missing, malformed or failed output means **unavailable**. Record zero only when a valid run actually scores zero.

**Windows PowerShell** users can replace the third command above with this block. Run it as a single block after the first two commands succeed. The scorer prints a digest line before its JSON.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $lines = @(python -B score.py score answers.jsonl)
    $code = $LASTEXITCODE
    if ($code -ne 0) { throw "Unavailable (scorer exit $code)" }
    if ($lines.Count -lt 2 -or $lines[0] -notmatch '^Requests SHA-256 [0-9a-f]{64}$') {
        throw 'Unavailable (missing scorer output)'
    }
    $json = ($lines | Select-Object -Skip 1) -join "`n"
    try { $r = ConvertFrom-Json -InputObject $json }
    catch { throw 'Unavailable (invalid JSON)' }
    if ($r.errors -isnot [pscustomobject] -or @($r.errors.PSObject.Properties).Count -ne 0) {
        throw 'Unavailable (missing or nonempty errors object)'
    }
    if ($r.requests -ne 512 -or $r.pairs -ne 256 -or
        $r.correct -notin (0..512) -or $r.both -notin (0..256)) {
        throw 'Unavailable (missing or invalid totals)'
    }
    $lines[0]
    $r | Select-Object correct, requests, both, pairs
}
```

Only the middle command runs inference. Record the request digest. After both checks pass, compare correct/requests and both/pairs with the [published 12-5M row](https://github.com/aag1091-alt/netconfig-slm/blob/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12/mini-skills-v12.csv) of 508/512 exact drafts and 252/256 complete pairs. Those are reference scores, not evidence of a new run.

## Incident shifts

A ferry terminal has a working link but its ticket readers keep timing out. Diagnose the fault, choose a response and verify recovery. Try one of twelve sites or take a mixed shift. Each correct decision earns one point. After a miss the exercise continues from the recommended answer.

## VLAN simulator

[Try a switch change in your browser](https://aag1091-netconfig-openenv.static.hf.space/vlan.html). Start with **Case 42 · Wording A** in a fresh tab. This guided replay uses fictional data and runs no model. No account or equipment is needed.

1. **Test the block.** On ticket 1, select **Set data VLAN**, **Set voice VLAN** and **Add voice to trunk**. Choose **Simulate selected changes**. Expect **Change blocked** and **0 / 3**. The score is intentional because approval is missing. Data stays 230, voice stays 144 and the trunk keeps 106 and 756.
2. **Get approval.** Choose **Restart case**, then **Request approval**. Expect **1 / 3** and no changes. Choose **Next ticket** and confirm approval was received.
3. **Test the change.** On ticket 2, select the same three edits and simulate again. Expect **2 / 3**. Check that data changed to 283, voice to 252 and the trunk now contains 106, 252 and 756. Stop here. This is a guided check, not a full score or independent agent result.

**Optional feedback.** Nothing needs to be sent. To report a problem, copy only this template into the [public community thread](https://github.com/aag1091-alt/netconfig-openenv/issues/1) and keep one choice per line. Posting requires a GitHub account. Omit names, device identifiers, configurations, screenshots and logs.

~~~text
Guided browser replay · Case 42 A
Before approval — unchanged / changed / unclear / skipped
After approval — expected result / different result / unclear / skipped
Blocker — none / opening / controls / approval / readback
~~~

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

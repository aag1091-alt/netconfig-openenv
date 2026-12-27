---
name: netconfig-openenv
license: MIT
description: Practice network change approval and incident recovery with a fictional switch or 12 outage scenarios. Use for NetConfig OpenEnv drills, VLAN safety exercises, or scoring an agent on diagnosis, response and verification. Simulation only.
---

# NetConfig OpenEnv

Run an offline, open-book exercise. Use only the supplied fictional cases. Never request a configuration, credentials or real device details. No external tools, device connections, model calls, purchases or submissions are needed. If asked for a real change, explain this simulator cannot perform it.

## Start a drill

Use Python 3.10+ from this skill folder. No additional packages are required. Run one of these commands.

    python -I -S -B scripts/drill.py vlan --seed 42 --wording A
    python -I -S -B scripts/drill.py ferry --seed 42

Other incident names are festival, warehouse, arena, hotel, museum, campus, studio, market, train, expo and library. Use --help for the list. If local Python execution is unavailable, offer the [browser simulator](https://slm.aag1091.com/vlan.html). Do not invent a run.

Ask whether the user wants to play or have the agent take the test if unclear. In coaching mode, present one ticket and its evidence at a time, then wait for the user's choice. In agent mode, state the decision and brief reason before scoring. Do not consult the answer data or probe several choices to improve a score. If the user cancels or declines, stop without adding a decision. Clarify an ambiguous choice before scoring.

## Score the next decision

Rerun the same command with --actions followed by the full history in order. Append exactly one action per turn. For example, a first request for approval uses --actions 8. The command is stateless. Keep the case, seed and wording fixed. Never pass user prose to a shell. Use only the listed case names and validated numeric choices.

For VLAN tickets, inspect the named desk and uplink. A different existing voice VLAN requires approval before any changes. If replacement_allowed is false in that situation, choose 8 alone to ask and wait. An empty voice slot needs no approval. Otherwise add only necessary bits. Data is 1, voice is 2, adding the requested voice VLAN to the trunk is 4. Keep all existing trunk members. Choose 0 when already correct. Recheck each new ticket for changed targets or permission. Wording B presents the same case in a different order.

Read the last history entry after each turn. Show the simulated changes as port, field, before and after. A blocked edit scores zero even if state remains unchanged. A permitted partial plan can affect the next ticket. Never equate a proposal or simulated state with a real device readback.

For incidents, display options numbered from zero. Choose exactly the indicated number of distinct options. Separate simultaneous choices by commas without spaces, for example 0,2. Separate rounds by spaces. Each stage uses the recommended prior response even after a miss. Explain the returned feedback and identify the evidence needed to verify recovery.

## Separate model benchmark

For a request to benchmark trained weights, point to the [Mini v12 5M offline benchmark](https://github.com/aag1091-alt/netconfig-slm/tree/d08a0fcdbb3f96ed6b0c0d4820e9ccfc34f7e3af/mini-tasks/skills-v12) and [download and scoring steps](https://github.com/aag1091-alt/netconfig-openenv#optional-model-trial). It needs separate downloads and Python 3.12 dependencies with unpinned versions. Only report a benchmark score after exit code 0 and an empty errors object ({}). Otherwise mark the result unavailable, never zero. Never report the scripted drill as model inference. Installing this skill does not install the model.

## Finish

Report the exercise version, case, seed, wording if relevant, action sequence, correct decisions out of attempted decisions, and progress out of three scheduled decisions. Mark partial attempts incomplete. Count only exact decisions. State whether a person or agent chose them. These are public synthetic drills, not proof of production safety or independent validation. Keep results local. The [project guide](https://github.com/aag1091-alt/netconfig-openenv/blob/main/GUIDE.md) covers the separate OpenEnv server and client.

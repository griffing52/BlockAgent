<h1 align="center">BlockAgent</h1>

<p align="center">
  <b>A Python toolkit that lets coding agents build Minecraft structures a player can walk through.</b>
</p>

<p align="center">
  <a href="#installation">Installation</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#the-check">The check</a> ·
  <a href="#running-an-agent">Running an agent</a> ·
  <a href="#pilot-results">Results</a> ·
  <a href="#limitations">Limitations</a>
</p>

<p align="center">
  <img src="docs/teaser.png" width="100%" alt="Five houses built by a coding agent with BlockAgent, shown whole and with the upper layers removed">
</p>
<p align="center">
  <sub>Five houses written as Python programs by a coding agent (Codex CLI, GPT-6.1 Sol), drawn by BlockAgent's own
  renderer. Top: exterior. Bottom: the same builds with every layer above <code>y = 3</code> hidden.</sub>
</p>

## Overview

Language models asked to emit Minecraft builds block by block produce shells: boxes with no door, floors no
player can reach, roofs that float. BlockAgent takes the approach that
[BrickAgent](https://arxiv.org/abs/2610.12452) took for LEGO and applies it to voxel buildings. The agent writes
a build program against a small API, runs a checker that names the coordinates of every problem, looks at
renders of the result, and revises until the build is valid and looks right.

The toolkit has three parts:

- **A build API** at the level a builder thinks in: walls, doors, stairs, roofs, and sub-builds that can be
  rotated and stamped, over a catalogue of 437 Minecraft blocks with their states.
- **A located checker** that walks a player through the build and reports what is wrong and where, for example
  `door_blocked at (8, 1, 11): (8, 2, 12) is solid`.
- **A renderer made for a model to read**: flat colours, block outlines, coordinate labels on the edges,
  cutaways by layer or by region, and text floor plans.

The package depends only on `numpy` and `pillow` and is about 1,200 lines, short enough for an agent to read in
full before it starts. It also contains a harness that runs a coding agent on a list of prompts, one container
per task, and verifies what comes back.

## Installation

```bash
git clone <this repository> && cd BlockAgent
pip install -e .
```

Python 3.10 or later. Docker is needed only for the agent harness.

## Quick start

```python
from blockagent import Build, check, view, plan

b = Build("cottage", size=(16, 12, 16))
b.box((2, 0, 2), (10, 4, 9), "oak_planks")       # hollow shell
b.door((6, 1, 9), facing="south")
b.fill((3, 2, 2), (4, 2, 2), "glass_pane")
b.gable_roof((1, 5, 1), (11, 5, 10), "spruce_stairs", ridge="x", gable="oak_planks", cap="spruce_slab")

report = check(b)
print(report)                  # PASS or FAIL, then one line per finding with coordinates
print(plan(b, 1, report))      # layer y=1 as text, with the cells the player reached
view(b, "preview.png")         # camera at the south-east corner; top=4 opens the roof
b.write("build.schem")         # Sponge schematic for WorldEdit, or build.npz
```

Coordinates are `(x, y, z)` with x east, y up and z south. Layer `y = 0` rests on the ground.

| Module | Contents |
| --- | --- |
| `blocks.py` | The block catalogue: names, shape class, states, colours. `find` searches it, `describe` explains one block, `rotate` turns a block state |
| `build.py` | `Build`: `set`, `fill`, `box`, `walls`, `line`, `clear`, `replace`, `door`, `stairs`, `ladder`, `gable_roof`, `pyramid_roof`, and `place` for rotated sub-builds |
| `check.py` | `check`: the player walk and its located findings |
| `view.py` | `view`, `sheet`, `plan`: renders with cutaways and coordinate labels, and text floor plans |
| `export.py` | Sponge `.schem` export |

## The check

A player one block wide and two tall starts on the ground around the build, steps up one block, drops up to
three, climbs ladders and passes doors, gates and trapdoors. A cell counts as inside when it has a roof above and
walls in at least three of the four directions. Errors fail the check; warnings do not.

| Error | Meaning |
| --- | --- |
| `empty`, `not_on_ground` | nothing was built, or nothing touches `y = 0` |
| `floating` | blocks connected to nothing that reaches the ground |
| `unsupported` | sand, gravel, concrete powder or an anvil with nothing under it |
| `door_half`, `door_floating` | a door missing a half, or with no block under it |
| `door_blocked`, `door_sideways`, `door_step` | a door that cannot be walked through, faces across its opening, or opens onto a drop |
| `no_room` | no roofed, walled space where the player can stand |
| `not_enterable` | the player cannot get from outside to any room |
| `room_unreachable` | a room the player cannot reach that has windows, a door or furnishing, or is a whole floor (24 or more standing cells) |

Warnings: `sealed_space`, `open_to_sky`, `low_ceiling`, `no_windows`, `no_light`, `no_door`.

**Calibration on human builds.** On 400 houses built by people, `check` agrees with an independently written
walk-through probe on whether the house can be entered for 92% of them, and 77% pass every walk check. Houses
cut out of a world often lose the ground in front of their doors, so for such data use
`check(build, start="anywhere")`, which lets the player start on any standable cell.

## Running an agent

The harness gives each task an empty workspace in a fresh container, sends the prompt in
[`scripts/prompt.md`](scripts/prompt.md), and expects `build.py` (whose `build()` returns the `Build`) and
`build.npz` back. [`scripts/verify.py`](scripts/verify.py) then rebuilds and checks the result in a second
container with the network off, because `build.py` is model-written code.

```bash
docker build -t blockagent .
docker build -t blockagent-codex -f Dockerfile.codex .     # Codex CLI
docker build -t blockagent-qwen  -f Dockerfile.qwen  .     # Qwen Code
```

**A hosted model through Codex CLI.** The run stops starting new tasks once the budget is reached.

```bash
export OPENAI_API_KEY=...
python scripts/run_agent.py --agent codex --model gpt-6.1-sol --effort high --budget-usd 5 \
    --tasks benchmark/example/tasks.json --out runs/codex_example
```

**A local model through Qwen Code**, served by Ollama or any OpenAI-compatible server. The model needs room for
the toolkit source, the session and its own reasoning, so give it a 128k context if it fits and tell the harness
the size with `--context`, which lets the agent compact its history before the server cuts a response off.

```bash
printf 'FROM qwen4\nPARAMETER num_ctx 131072\n' > Modelfile && ollama create qwen4-ctx128k -f Modelfile
python scripts/run_agent.py --agent qwen --model qwen4-ctx128k --context 131072 \
    --base-url http://127.0.0.1:11434/v1 \
    --tasks benchmark/example/tasks.json --out runs/qwen_example
```

When the server listens on loopback, the harness relays that one port to the container, so the agent reaches the
model and nothing else on the host.

A run folder holds `config.json`, `records.jsonl` (one line per task: validity, findings, token use, cost, wall
time), `summary.json`, the prompts as sent, and one workspace per task with the agent's files, its event log,
`verification.json` and the verified build. Tasks are a JSON list of `{"id", "prompt"}`; see
[`benchmark/example/tasks.json`](benchmark/example/tasks.json).

## Pilot results

Five house prompts (a library, a bakery, a Japanese house, a suburban house with a pool, a starter house), one
attempt each, grid at most 32 per side. *Valid* is the external verification. *Interior reached* is the share of
indoor floor a player reaches from outside, measured by a separate probe that is not part of this package.

| Agent | Model | Where it ran | Valid | Blocks (mean) | Tool calls (mean) | Time per build | Cost per build | Interior reached | Every floor reached |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Codex CLI | GPT-6.1 Sol, high reasoning | OpenAI API | 5 / 5 | 3,398 | 17.8 | 6 min | $0.38 | 97% | 5 / 5 |
| Qwen Code | Qwen4-35B-A3B, Q4, 128k context | one 16 GB GPU plus CPU | 5 / 5 | 1,521 | 64.2 | 42 min | $0 | 51% | 1 / 5 |

Both agents deliver valid, recognisable houses. The hosted model's are larger and more detailed, and a player
reaches nearly all of their floor area; the local model's pass the check but leave upper floors without a way up
in four of five builds. The local model needed a 128k context window: at 64k, two of the first three sessions
ran out of context mid-thought and delivered an invalid build or none.

The pilot ran before the check treated an unreachable upper floor as an error; under the current rule three
of the five local-model builds fail. These are single runs on five prompts and say that the loop works, not how the agents rank. Passing the check is
close to guaranteed for an agent that iterates until it passes, so validity alone does not measure quality; a
benchmark with prompt-alignment questions and pairwise judging is planned.

## Tests

```bash
PYTHONPATH=src python -m pytest tests -q
```

## Limitations

- The catalogue covers the blocks and states that matter for buildings. Redstone, block entities (chest
  contents, sign text) and waterlogging are not modelled.
- Renders use flat colours, not textures.
- The player treats slabs and stairs as full blocks and does not swim, sprint-jump or place blocks.
- The inside test is geometric: a deep porch can count as inside, and a room with one large open side may not.
- The harness sandboxes the agent in a container, but a hosted agent still has network access during its session.

## Related work

BlockAgent follows the design of BrickAgent and its benchmark BrickBench
([arXiv:2610.12452](https://arxiv.org/abs/2610.12452)), which showed that general coding agents build valid LEGO
models when given a connection-level API, a located validity checker and renders. BlockAgent is an independent
implementation for voxel buildings and shares no code with it.

Minecraft is a trademark of Mojang Studios. This project is not affiliated with or endorsed by Mojang or
Microsoft.

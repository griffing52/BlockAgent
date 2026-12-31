# Examples

Six houses written by coding agents with the harness in [`scripts/`](../scripts). Each folder holds the agent's
`build.py` as delivered, apart from a first comment line naming the prompt and the model, the one-line request in
`prompt.txt`, a render (left: exterior, right: the same view with the upper layers hidden) and the build as a Sponge
schematic, `build.schem`, for WorldEdit. The full prompt the agent received is [`scripts/prompt.md`](../scripts/prompt.md)
with the request in place of `{{prompt}}`. One attempt per prompt; these were picked from valid builds to show a
range of styles and sizes.

| Render | Prompt | Written by | Blocks |
| --- | --- | --- | --- |
| [<img src="canopy-treehouse/render.png" width="320" alt="Tree house">](canopy-treehouse) | Round TreeHouse (a Minecraft tree house) | GPT-6.1 Sol, Codex CLI | 4,261 |
| [<img src="stone-manor/render.png" width="320" alt="Stone manor">](stone-manor) | Big Stone House (a Minecraft stone house) | GPT-6.1 Sol, Codex CLI | 4,682 |
| [<img src="desert-courtyard/render.png" width="320" alt="Sandstone courtyard house">](desert-courtyard) | Desert Sandstone House (a Minecraft stone house) | GPT-6.1 Sol, Codex CLI | 3,067 |
| [<img src="tiny-cottage/render.png" width="320" alt="Tiny cottage">](tiny-cottage) | Tiny House (a Minecraft starter house) | GPT-6.1 Sol, Codex CLI | 1,056 |
| [<img src="winter-cottage/render.png" width="320" alt="Winter cottage">](winter-cottage) | Small Winter House (a Minecraft stone house) | GPT-6.1 Sol, Codex CLI | 2,472 |
| [<img src="suburban-pool/render.png" width="320" alt="Modern house with pool">](suburban-pool) | Small Suburban House with Pool (a Minecraft modern house) | Qwen4-35B-A3B, Qwen Code | 1,840 |

All six pass `check` with no errors and one `open_to_sky` warning each (a deck, courtyard or garden).

To rebuild one from its source and check it, from the repository root:

```bash
pip install -e .
python scripts/verify.py examples/winter-cottage
```

`verify.py` imports `build()`, runs `check`, prints the report and writes `verification.json` and `verified.npz` into
the folder. The same check in the container, as the harness runs it:
`docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD/examples/winter-cottage:/work" blockagent python /opt/blockagent/scripts/verify.py /work`.
Running `python build.py` inside a folder instead runs the agent's own preview code, which writes extra images
(`suburban-pool` writes them into a `render/` folder that must exist first).

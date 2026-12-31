# Does a seed reproduce a screen?

This is a separate follow-up to the original study. It repeats only the moving-target experiment. Five synthetic worklist briefs × two prompt conditions × three requested seeds × four routes yielded **120 primary responses**. Each route also received five exact repeats of the guided brief at seed 17. These 20 control responses are excluded from the primary counts.

## Recount or replay

From the repository root, run `python replication/check.py` with standard Python. To render every response again, install the [bench dependencies](../bench/README.md) and run `python replication/check.py --browser`. A changed click or geometry reports a difference. Fonts, platform and browser versions affect line wrapping. To save your own results without overwriting the archived run, use `python replication/check.py --save-new local-replay.json`.

`requests.json` contains the exact system and user prompts, request order, model IDs, temperature (0.6) and token ceiling (2600). `outputs.jsonl` contains the unedited final responses as inert text, with provider and condition metadata. `outcomes.json` records output hashes, pointer results and displacement. The harness shares the isolated QuickJS and Chromium setup used in the original study. The website never runs this generated JavaScript.

## What happened

Each primary test aims at row four at 390 × 844 CSS pixels and lengthens the names of the first three records. The test records the action under the old pointer position. Identical-data redraws served as controls. Two cases could not reach the click test and stay in the denominator.

| Requested model | Target | Other ID | No action | Untestable | Briefs with differing outcomes across seeds |
|---|---:|---:|---:|---:|---:|
| Qwen3 Coder Flash | 23 | 0 | 6 | 1 | 4/10 |
| Gemini 3.1 Flash Lite | 10 | 3 | 17 | 0 | 7/10 |
| DeepSeek V4.1 Flash 1214 | 2 | 4 | 24 | 0 | 4/10 |
| Gemma 4 31B IT | 3 | 4 | 22 | 1 | 5/10 |

The Qwen output did not render. The Gemma output had no matching target. “Differing outcomes” includes the untestable category.

In the 20 repeat pairs, five matched the original code byte for byte and eleven reached the same outcome category. All five byte matches came from the Gemini route. We requested seeds 17, 103 and 911 via OpenRouter with parameter support required, no fallback on a request and no reasoning requested for routes with that option. A requested seed does not prove that a provider applied it deterministically. Each model used one observed upstream provider, listed in the capture. The control demonstrates variability even at the same seed. Differences cannot be attributed solely to the seed, model size or provider. These counts describe the saved samples. They do not measure user behaviour or rank coding assistants.

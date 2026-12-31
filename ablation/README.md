# What does an agent need to fix a UI that already passes?

The [original study](../bench/README.md) only gave agents the recorded failure together with a written rule. It could not say whether the recording worked alone. This follow-up separates them.

Three Claude models (Opus 5.6, Sonnet 5.6 and Haiku 5.5) each revised their own five `guide` outputs under five conditions, twice: **150 new revisions**. Each was scored once with the published `repairs` test. That test uses 375px, IDs and names the models never saw, and the full original contract.

| Added to "audit and revise" | Arm | All | Failing parents | Opus | Sonnet | Haiku | Median actions visible |
|---|---|---:|---:|---:|---:|---:|---:|
| Nothing | `review` | 2/30 | 0/28 | 0/10 | 2/10 | 0/10 | 8 |
| A report that the checks pass | `trace` | 3/30 | 1/28 | 0/10 | 3/10 | 0/10 | 8 |
| One recorded failure | `replay` | 22/30 | 20/28 | 10/10 | 10/10 | 2/10 | 7.5 |
| A written stability rule | `rule` | 23/30 | 21/28 | 10/10 | 10/10 | 3/10 | 6 |
| The rule and the recorded failure | `evidence` | 25/30 | 23/28 | 10/10 | 10/10 | 5/10 | 6 |

One parent (Sonnet, orders) already passed. "Failing parents" leaves out its two revisions per arm.

## What it shows

- Another audit, with or without a passing report, almost never repaired the problem.
- A recorded failure alone did about as well as the written rule.
- The first run made rule plus recording look clearly better than the rule: 14 against 11 of 15. Here it is 25 against 23 of 30. The difference is again only in Haiku.

## Check it

From the repository root. The first command needs only standard Python. The second needs the [bench dependencies](../bench/requirements.txt).

```sh
python ablation/check.py
python ablation/check.py --browser
```

`outputs.jsonl` has the unedited answers with hashes of each answer and prompt. `check.py` rebuilds all 150 prompts from the fixtures. `outcomes.json` has the result of each test. Fonts, browser and OS affect line wrapping. The saved run used the environment described in the [bench README](../bench/README.md).

## Method and limits

- **Order of work.** The `replay`, `rule` and `evidence` runs were planned before any new generation. Fresh `review` and `trace` runs were added after seeing those 90 results, because each had only one saved run. No answer was discarded or requested again.
- **Settings.** Low effort, no tools and the original system prompt, through the Claude Code CLI.
- **Repair, not discovery.** We supplied the failure. Nothing here shows that an agent would find it.
- **The passing report was accurate.** It covered the original checks, which never moved the target.
- **Not 30 independent cases.** Each arm has 15 parents revised twice. All share one type of screen and one interaction bug.
- **Unequal instructions.** The rule also asks for five actions within an 800px screen. The recorded failure does not.
- **Synthetic data and a simulated pointer.** There were no human participants. These counts are not production failure rates or a model ranking.

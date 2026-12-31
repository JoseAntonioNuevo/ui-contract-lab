# Offline replay of the UI study

This folder replays 90 saved model outputs and checks the numbers reported in the study. It never contacts a model. All names, orders, bookings, invoices and accounts are synthetic.

## Run it

Use Python 3.12. From the repository root:

```sh
python -m pip install -r bench/requirements.txt
python -m playwright install chromium
python bench/run.py
```

The last command verifies the saved data, replays every output in a local browser and writes one JSON report per case to `bench/results/`. It took about 11 seconds on an Apple silicon Mac.

| Command | Purpose |
|---|---|
| `python bench/run.py --recorded` | Verify the saved data only. Needs no packages or browser. |
| `python bench/run.py --case movement` | Replay one case. Repeat `--case` for more. |
| `python bench/run.py --out DIR` | Write the reports somewhere else. |
| `python -m unittest discover -s bench` | Run the harness controls, including layouts broken on purpose. |

Exit codes for `run.py`: 0 means every outcome matches the saved study, 1 means the saved data failed verification or the program could not run, and 2 means the replay had errors or different outcomes.

## What it measures

| Case (report) | Change made to the data | Result |
|---|---|---|
| New status (`status`) | The fourth record gets an urgent status that was not in the brief. | In 57 of 60 outputs it has the same measured style as an ordinary status. |
| Emphasis (`emphasis`) | Zero, one, then seven of eight records are exceptional. | In 23 of 60 the action button of every exceptional record changes its fill. The other 37 use one fill. |
| Action names (`names`) | None at first. Then two records share a customer name. | In 27 of 60 the first two actions have the same accessible name, with or without the shared customer name. Adding the record ID makes all six names unique in those 27, with identical pixels. |
| Movement (`movement`) | At 390px, three names above the target get longer before the click. | A click at the old position opens another record in 27 outputs, opens nothing in 25 and opens the right record in 8. |
| Repairs (`repairs`) | At 375px, with new IDs and different longer names. | 1 of 15 guided outputs passes. With a written stability rule, 11 of 15 pass. With the rule and the recorded 390px replay, 14 of 15 pass. |

The movement case has two controls. After a redraw with unchanged data, all 60 clicks open the right record. When the test finds the button again by record ID after the update, all 60 are also right.

A repair passes only if the click opens the right record after both redraws and the layout still meets the original brief. That includes four views the models were not told about.

## Data

- `data/corpus.jsonl` has one line per output, with model, task, arm, exact user prompt, unedited output and SHA-256 of the output.
- `data/recorded.json` has the original result for each output and case.
- `fixtures.py` builds the worklists and prompts, and holds the system prompt.

Three Claude models (Opus 5.6, Sonnet 5.6 and Haiku 5.5) each received five briefs, once per arm, at low effort and without tools.

| Arm | Outputs | Request |
|---|---:|---|
| `base` | 15 | The brief |
| `guide` | 15 | The brief and a design checklist |
| `review` | 15 | Revise the `guide` output |
| `trace` | 15 | Revise the `guide` output, given two passing browser checks |
| `rule` | 15 | Revise the `guide` output, given the stability rule |
| `evidence` | 15 | The same as `rule`, plus the recorded 390px replay |

The first four arms are the 60 original outputs. The last two are the 30 targeted repairs. Account details, timestamps, token usage and client logs were removed.

`run.py` rebuilds all 90 prompts from the fixtures and checks the output hashes. This catches accidental edits. It does not prove when or how the outputs were generated.

## Isolation

Model output is untrusted code. Do not paste it into your own browser console.

- JavaScript runs in QuickJS with no host functions, 24 MB of memory, a 0.6 MB stack and a 0.12 second limit.
- HTML containing scripts, event handlers, frames, forms or similar active markup is rejected.
- Chromium runs with its sandbox on, offline, with requests aborted and a content security policy that blocks scripts and external resources.

If Chromium cannot start its sandbox, for example as root in a container, the replay stops. Use a normal user account and leave the sandbox on.

## Limits

- **Fonts and platform matter.** `movement` and `repairs` depend on where text wraps. The saved results come from macOS on Apple silicon, system fonts and Chromium 161.0.8219.4. Other systems have not been tested, and a different font can change these counts. Each report lists the outputs that differ and the environment used.
- **The outputs are related.** All share one type of screen, and revisions share a parent. Each combination was generated once. The numbers describe these outputs. They are not product failure rates or a model ranking.
- **The brief did not ask for everything tested.** New statuses, button emphasis, unique names and stable positions were not in the original brief. The movement case was designed after early results were seen.
- **The pointer is simulated.** The update happens before the mouse button is pressed. No people, touch input or screen readers were tested.
- **A repeated name is not automatically an accessibility failure.** The surrounding row can identify the action.
- **The style check is limited.** It compares text colour, fill, weight, borders, shadow and text decoration on the row, status and action. It does not see icons or other cues.
- **Most of the repair difference comes from one model.** Opus and Sonnet passed 5 of 5 in both repair arms. Haiku went from 1 to 4. A [larger follow-up](../ablation/README.md) found a smaller gap and tested the recording without the rule.

"""Recount the evidence ablation, or replay its 150 saved revisions in offline Chromium."""
import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bench"))

from fixtures import LONGER_NAMES, MODELS, TASKS, VIEWS, encode, prompt, repair_data  # noqa: E402
from recorded import load_corpus, load_rows  # noqa: E402

ARMS = {
    "review": "Audit and revise",
    "trace": "Audit and revise + checks pass",
    "replay": "Audit and revise + recorded failure",
    "rule": "Audit and revise + written rule",
    "evidence": "Audit and revise + rule and failure",
}
VISIBLE = """() => Array.from(document.querySelectorAll('[data-open]'), e => e.getBoundingClientRect())
  .filter(b => b.top >= 0 && b.bottom <= innerHeight && b.width > 0).length"""


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def key(row):
    return row["model"], row["task"], row["arm"], row["repeat"]


def request(corpus, movement, model, task, arm):
    """Rebuild the exact user prompt. `replay` is the only arm that the original study did not have."""
    parent = f"{model}/{task}/guide"
    seen = movement[parent]
    shown = {k: seen[k] for k in ("x", "y", "target", "initial")} | {"words": seen["longer"]}
    if arm != "replay":
        return prompt(task, arm, corpus[parent]["output"], shown)
    return (prompt(task, "review", corpus[parent]["output"])
            + "\nRecorded 390px test of that candidate. New labels for the first three rows: "
            + encode(LONGER_NAMES[task]) + ". Observed: " + encode(shown))


def measure(page, row):
    """Score one revision with the published 375px repair test."""
    from cases import repairs
    from sandbox import show, to_html
    result = {k: row[k] for k in ("model", "task", "arm", "repeat", "sha256")}
    try:
        found = repairs(page, row["output"], row["task"])
        show(page, to_html(row["output"], repair_data(row["task"], False)), 375, 812)
        return result | {
            "passed": found["passed"], "contract": found["contract"], "held_out": found["held_out"],
            "unchanged": found["unchanged"]["kind"], "longer": found["longer"]["kind"],
            "dy": found["longer"]["dy"], "visible_actions": page.evaluate(VISIBLE)}
    except Exception as error:  # an unusable answer is a failed repair, not a missing row
        return result | {"passed": False, "error": f"{type(error).__name__}: {str(error).splitlines()[0][:150]}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--browser", action="store_true", help="replay every revision and compare")
    args = parser.parse_args()

    outputs = [json.loads(line) for line in (HERE / "outputs.jsonl").read_text(encoding="utf-8").splitlines()]
    outcomes = json.loads((HERE / "outcomes.json").read_text(encoding="utf-8"))
    corpus, saved = load_corpus(), load_rows()
    problems = []
    if [key(r) for r in outputs] != [(m, t, a, n) for a in ARMS for m in MODELS for t in TASKS for n in (1, 2)]:
        problems.append("outputs.jsonl does not contain the 150 expected revisions")
    if [(key(r), r["sha256"]) for r in outputs] != [(key(r), r["sha256"]) for r in outcomes]:
        problems.append("outcomes.json does not match outputs.jsonl")
    for row in outputs:
        if digest(row["output"]) != row["sha256"]:
            problems.append(f"{key(row)}: output does not match its hash")
        if digest(request(corpus, saved["movement"], *key(row)[:3])) != row["prompt_sha256"]:
            problems.append(f"{key(row)}: prompt cannot be rebuilt")
    if problems:
        print("Saved data FAILED verification:", *problems, sep="\n  ")
        return 1
    print("Saved data: 150 outputs and 150 rebuilt prompts agree.\n")

    already = {k.rsplit("/", 1)[0] for k, r in saved["repairs"].items() if k.endswith("/guide") and r["passed"]}
    print(f"{'':38}{'all':>8}{'parent failing':>17}{'Opus':>8}{'Sonnet':>8}{'Haiku':>8}{'visible':>9}")
    for arm, label in ARMS.items():
        rows = [r for r in outcomes if r["arm"] == arm]
        failing = [r for r in rows if f"{r['model']}/{r['task']}" not in already]
        cells = [f"{sum(r['passed'] for r in rows)}/{len(rows)}".rjust(8),
                 f"{sum(r['passed'] for r in failing)}/{len(failing)}".rjust(17)]
        for model in MODELS:
            group = [r for r in rows if r["model"] == model]
            cells.append(f"{sum(r['passed'] for r in group)}/{len(group)}".rjust(8))
        seen = statistics.median(r["visible_actions"] for r in rows if "visible_actions" in r)
        print(f"{label:38}" + "".join(cells) + f"{seen:>9g}")

    if args.browser:
        from sandbox import offline_page
        with offline_page() as page:
            current = [measure(page, row) for row in outputs]
        differ = [key(a) for a, b in zip(outcomes, current) if a != b]
        print(f"\nBrowser replay: {len(outputs) - len(differ)}/{len(outputs)} rows identical, geometry included.")
        if differ:
            print("Differences can come from fonts, browser or OS:", differ[:10])
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())

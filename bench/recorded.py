"""Load and verify the saved study data. Standard library only."""
import hashlib
import json
from collections import Counter
from pathlib import Path

from fixtures import MODELS, ORIGINAL_ARMS, REPAIR_ARMS, TASKS, prompt

DATA = Path(__file__).parent / "data"

# The published totals. Both the saved rows and a fresh replay are compared with these.
PUBLISHED = {
    "status": {"n": 60, "labels_kept": 60, "same_as_control": 60, "ordinary_style": 57},
    "emphasis": {"n": 60, "exception_fill_changes": 23, "single_fill": 37},
    "names": {"n": 60, "repeated": 27, "repeated_same_customer": 27, "unique_with_id": 27, "pixels_unchanged": 27},
    "movement": {"n": 60, "unchanged_same": 60, "longer_other": 27, "longer_miss": 25, "longer_same": 8,
                 "found_by_id": 60},
    "repairs": {"n": 45, "guide_passed": 1, "rule_passed": 11, "evidence_passed": 14},
}


def load_corpus():
    with (DATA / "corpus.jsonl").open(encoding="utf-8") as lines:
        return {row["id"]: row for row in map(json.loads, lines)}


def load_rows():
    return json.loads((DATA / "recorded.json").read_text(encoding="utf-8"))


def expected_ids(case):
    arms = ["guide"] + REPAIR_ARMS if case == "repairs" else ORIGINAL_ARMS
    return [f"{model}/{task}/{arm}" for model in MODELS for task in TASKS for arm in arms]


def totals(case, rows):
    """Count outcomes. A row with an error counts in n and in nothing else."""
    out = {"n": len(rows)}
    good = {key: row for key, row in rows.items() if "error" not in row}
    if case == "movement":
        kinds = Counter(row["longer"]["kind"] for row in good.values())
        out["unchanged_same"] = sum(row["unchanged"]["kind"] == "same" for row in good.values())
        out.update({"longer_" + kind: kinds[kind] for kind in ("other", "miss", "same")})
        out["found_by_id"] = sum(row["found_by_id"] for row in good.values())
    elif case == "repairs":
        for arm in ["guide"] + REPAIR_ARMS:
            out[arm + "_passed"] = sum(row["passed"] for key, row in good.items() if key.endswith("/" + arm))
    else:
        for field in list(PUBLISHED[case])[1:]:
            out[field] = sum(bool(row[field]) for row in good.values())
    return out


def verify():
    """Return a list of problems in the saved data, empty when everything agrees."""
    problems = []
    corpus, recorded = load_corpus(), load_rows()
    ids = [f"{m}/{t}/{a}" for m in MODELS for t in TASKS for a in ORIGINAL_ARMS + REPAIR_ARMS]
    if list(corpus) != ids:
        return ["corpus.jsonl does not contain the 90 expected outputs"]
    for key, row in corpus.items():
        if hashlib.sha256(row["output"].encode()).hexdigest() != row["sha256"]:
            problems.append(key + ": output does not match its hash")
        guide = f"{row['model']}/{row['task']}/guide"
        replay = recorded["movement"][guide]
        shown = {k: replay[k] for k in ("x", "y", "target", "initial")} | {"words": replay["longer"]}
        if prompt(row["task"], row["arm"], corpus[guide]["output"], shown) != row["prompt"]:
            problems.append(key + ": prompt cannot be rebuilt from the fixtures")
    for case, expected in PUBLISHED.items():
        if list(recorded[case]) != expected_ids(case):
            problems.append(case + ": unexpected set of rows")
        elif totals(case, recorded[case]) != expected:
            problems.append(f"{case}: saved rows give {totals(case, recorded[case])}, published {expected}")
    return problems

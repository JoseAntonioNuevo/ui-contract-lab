"""Recount the captured set or replay the recorded responses in offline Chromium."""

import argparse
from collections import Counter
import sys
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "bench"))


def read(fname):
    return json.loads((HERE / fname).read_text())


def key(row):
    return (row["model"], row["task"], row["arm"], row["seed"], row["repeat"])


def measure(page, row):
    from cases import stationary_click
    from sandbox import to_html, Rejected
    from fixtures import pointer_data

    page.mouse.move(1, 1)
    original = pointer_data(row["task"], False)
    updated = pointer_data(row["task"], True)
    try:
        v = stationary_click(
            page,
            to_html(row["raw"], original),
            to_html(row["raw"], updated),
            original["items"][3]["id"],
            390,
            844,
        )
        outcome = (
            v["longer"]["kind"] if v["unchanged"]["kind"] == "same" else "bad control"
        )
    except Rejected as exc:
        v = {}
        outcome = "no target" if "no target control" in str(exc) else "no render"
    return dict(
        model=row["model"],
        task=row["task"],
        arm=row["arm"],
        seed=row["seed"],
        repeat=row["repeat"],
        digest=sha256(row["raw"].encode()).hexdigest(),
        outcome=outcome,
        expected=v.get("target"),
        received=v.get("longer", {}).get("id"),
        dy=v.get("longer", {}).get("dy"),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--browser", action="store_true")
    parser.add_argument(
        "--save-new", type=Path, help="write a new capture to a non-existing file"
    )
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O so validation stays enabled")
    outputs = [
        json.loads(line) for line in (HERE / "outputs.jsonl").read_text().splitlines()
    ]
    requested = read("requests.json")
    assert len(set(map(key, outputs))) == len(outputs) == 140
    assert {key(r) for r in outputs} == {
        (model, j["task"], j["arm"], j["seed"], j["repeat"])
        for model in requested["models"]
        for j in requested["jobs"]
    }
    if args.browser or args.save_new:
        from sandbox import offline_page as chrome

        with chrome() as page:
            current = [measure(page, r) for r in outputs]
        if args.save_new:
            with args.save_new.open("x") as out:
                json.dump(current, out, indent=2)
            return
    recorded = read("outcomes.json")
    assert [key(r) for r in recorded] == [key(r) for r in outputs]
    assert all(
        sha256(r["raw"].encode()).hexdigest() == v["digest"]
        for r, v in zip(outputs, recorded)
    )
    if args.browser:
        diffs = [
            (key(a), a["outcome"], b["outcome"])
            for a, b in zip(recorded, current)
            if a != b
        ]
        if diffs:
            print(
                "Different outcomes or geometry. Check system fonts, browser and OS:",
                diffs[:10],
            )
            raise SystemExit(1)
    original = {key(x): x for x in recorded if not x["repeat"]}
    for model in requested["models"]:
        group = [x for x in original.values() if x["model"] == model]
        repeat = [r for r in recorded if r["repeat"] and r["model"] == model]
        assert len(group) == 30 and len(repeat) == 5
        exact = sum(
            x["digest"] == original[(*key(x)[:-1], False)]["digest"] for x in repeat
        )
        outcome = sum(
            x["outcome"] == original[(*key(x)[:-1], False)]["outcome"] for x in repeat
        )
        groups = [
            {x["outcome"] for x in group if x["task"] == t and x["arm"] == a}
            for t in {x["task"] for x in group}
            for a in ("guide", "base")
        ]
        print(
            model,
            dict(Counter(r["outcome"] for r in group)),
            "changed across seeds",
            sum(len(g) > 1 for g in groups),
            "/10",
            "repeat identical code",
            exact,
            "/5",
            "repeat identical outcome",
            outcome,
            "/5",
        )


if __name__ == "__main__":
    main()

"""Verify the saved study data, then replay every saved output offline. Never contacts a model."""
import argparse
import json
import os
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import version
from multiprocessing import get_context
from pathlib import Path

from fixtures import MODELS
from recorded import PUBLISHED, expected_ids, load_corpus, load_rows, totals, verify

TITLES = {
    "status": "1. A new urgent status",
    "emphasis": "2. One exception, then seven",
    "names": "3. Repeated action names",
    "movement": "4. A button that moves before the click (390px)",
    "repairs": "4b. Targeted repairs on unseen data (375px)",
}
# Depends on text layout, so fonts and platform can change it. The first three compare styles and names.
LAYOUT = {"movement", "repairs"}


def replay(model, selected):
    """Measure one model's outputs in a separate process and browser."""
    from cases import MEASURES
    from sandbox import offline_page
    corpus, rows = load_corpus(), {case: {} for case in selected}
    with offline_page() as page:
        browser = page.context.browser.version
        for case in selected:
            for key in expected_ids(case):
                if key.startswith(model + "/"):
                    try:
                        rows[case][key] = MEASURES[case](page, corpus[key]["output"], corpus[key]["task"])
                    except Exception as error:  # record it and keep the denominator intact
                        rows[case][key] = {"error": f"{type(error).__name__}: {str(error).splitlines()[0][:200]}"}
    return browser, rows


def outcome(case, row):
    """The part of a row that carries the finding, without pixel positions."""
    if "error" in row or case not in LAYOUT:
        return row
    keep = {k: row[k] for k in ("passed", "contract", "held_out", "found_by_id") if k in row}
    return keep | {k: (row[k]["kind"], row[k]["id"]) for k in ("unchanged", "longer")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recorded", action="store_true",
                        help="only verify the saved data (standard library, no browser)")
    parser.add_argument("--case", action="append", choices=PUBLISHED, help="replay only this case (repeatable)")
    parser.add_argument("--out", type=Path, default=Path(__file__).parent / "results", help="report directory")
    args = parser.parse_args()

    problems = verify()
    if problems:
        print("Saved data FAILED verification:", *problems, sep="\n  ")
        return 1
    print("Saved data: 90 outputs, 90 rebuilt prompts and all published totals agree.")
    if args.recorded:
        for case, expected in PUBLISHED.items():
            print(f"\n{TITLES[case]}\n  " + ", ".join(f"{k} {v}" for k, v in expected.items()))
        return 0

    selected = [case for case in PUBLISHED if not args.case or case in args.case]
    with ProcessPoolExecutor(len(MODELS), mp_context=get_context("spawn")) as pool:
        parts = list(pool.map(replay, MODELS, [selected] * len(MODELS)))
    environment = {"system": platform.system(), "machine": platform.machine(), "python": platform.python_version(),
                   "chromium": parts[0][0], "playwright": version("playwright"), "quickjs-ng": version("quickjs-ng")}
    print("Replay:", ", ".join(f"{k} {v}" for k, v in environment.items()))
    recorded = load_rows()
    args.out.mkdir(parents=True, exist_ok=True)
    failed = False
    for case in selected:
        rows = {key: row for _, part in parts for key, row in part[case].items()}
        found = totals(case, rows)
        errors = [key for key, row in rows.items() if "error" in row]
        differ = [key for key in rows if outcome(case, rows[key]) != outcome(case, recorded[case][key])]
        report = {"case": case, "title": TITLES[case], "environment": environment, "published": PUBLISHED[case],
                  "replayed": found, "outcomes_that_differ": differ, "errors": errors, "rows": rows}
        path = args.out / (case + ".json")
        path.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"\n{TITLES[case]}")
        for field, value in found.items():
            note = "" if value == PUBLISHED[case][field] else f"   (published {PUBLISHED[case][field]})"
            print(f"  {field:24}{value:>4}{note}")
        print(f"  per-output outcomes matching the saved study: {len(rows) - len(differ)}/{len(rows)}")
        if case in LAYOUT:
            exact = sum(rows[key] == recorded[case][key] for key in rows)
            print(f"  rows with identical pixel positions: {exact}/{len(rows)}")
            if differ and not errors:
                print("  Differences here can come from fonts or platform. See README.md.")
        for key in errors:
            print(f"  ERROR {key}: {rows[key]['error']}")
        print(f"  report: {os.path.relpath(path)}")
        failed |= bool(errors) or bool(differ)
    print("\nReplay", "differs from the saved study." if failed else "matches the saved study.")
    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

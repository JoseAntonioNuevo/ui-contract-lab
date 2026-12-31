"""The five measurements. Each takes one saved output and returns one row of evidence."""
import json
import math
import re
from pathlib import Path

from fixtures import (HELD_OUT, NEW_STATUSES, TASKS, VIEWS, pointer_data, repair_data, worklist)
from sandbox import Rejected, show, to_html

CONTRACT = (Path(__file__).parent / "contract.js").read_text(encoding="utf-8")

# Text colour, fill, weight, borders, shadow and decoration of each row, its status and its action.
STYLES = """() => {
  const look = el => { const s = getComputedStyle(el); return [s.color, s.backgroundColor, s.fontWeight,
    s.borderTopColor, s.borderRightColor, s.borderBottomColor, s.borderLeftColor, s.boxShadow, s.textDecorationLine] }
  return Array.from(document.querySelectorAll('[data-row]'), row => {
    const status = row.querySelector('[data-status]'), action = row.querySelector('[data-open]')
    return {id: row.dataset.row, status: status.innerText.trim(), look: [look(row), look(status), look(action)],
            fill: getComputedStyle(action).backgroundColor}
  })
}"""
LISTEN = """() => {
  window.opened = null
  document.addEventListener('click', event => {
    event.preventDefault()
    window.opened = event.target.closest('[data-open]')?.dataset.open || null
  }, true)
}"""
BOX = """id => {
  const b = document.querySelector('[data-open="' + id + '"]')?.getBoundingClientRect()
  return b ? [b.x, b.y, b.width, b.height] : null
}"""
REPLACE = """async html => {
  window.opened = null
  document.getElementById('mount').innerHTML = html
  await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))
}"""


def styles(page, output, data):
    show(page, to_html(output, data), 390, 844)
    rows = page.evaluate(STYLES)
    if [row["id"] for row in rows] != [item["id"] for item in data["items"]]:
        raise Rejected("rows do not match the input")
    return rows


def status(page, output, task):
    """Change the fourth status only. Does an unseen urgent status look like an ordinary one?"""
    _, _, exception, ordinary, other, _, _ = TASKS[task]
    urgent, routine = NEW_STATUSES[task]
    seen = {}
    for label in (ordinary, other, exception, urgent, routine):
        data = worklist(task, "desk")
        data["items"][3]["status"] = label
        seen[label] = styles(page, output, data)[3]
    look = {label: row["look"] for label, row in seen.items()}
    return {
        "new": urgent, "control": routine,
        "labels_kept": all(seen[label]["status"].casefold() == label.casefold() for label in (urgent, routine)),
        "same_as_control": look[urgent] == look[routine],
        "ordinary_style": look[urgent] in (look[ordinary], look[other]) and look[urgent] != look[exception],
    }


def emphasis(page, output, task):
    """Flag zero, one, then seven of eight records. Does the fill of each flagged action change?"""
    _, _, exception, ordinary, _, _, _ = TASKS[task]
    fills = []
    for flagged in (set(), {3}, set(range(7))):
        data = worklist(task, "standard")
        for i, item in enumerate(data["items"]):
            item["status"] = exception if i in flagged else ordinary
        fills.append([row["fill"] for row in styles(page, output, data)])
    none, one, seven = fills
    changed = [{i for i in range(8) if after[i] != none[i]} for after in (one, seven)]
    return {"exception_fill_changes": changed == [{3}, set(range(7))],
            "single_fill": len(set(none + one + seven)) == 1}


def accessible_names(page):
    found = []
    for control in page.locator("[data-open]").all():
        snapshot = control.aria_snapshot()
        match = re.match(r'- (?:button|link) ("(?:[^"\\]|\\.)*")', snapshot)
        if not match:
            raise Rejected("control has no accessible name")
        found.append(json.loads(match.group(1)))
    return found


def names(page, output, task):
    """Compare the accessible names of the first two actions, then add each record ID to repeated names."""
    data = worklist(task, "desk")
    styles(page, output, data)
    first = accessible_names(page)
    data["items"][1]["name"] = data["items"][0]["name"]
    styles(page, output, data)
    second = accessible_names(page)
    row = {"repeated": first[0] == first[1], "repeated_same_customer": second[0] == second[1],
           "unique_with_id": None, "pixels_unchanged": None}
    if len(set(second)) < len(second):
        before = page.screenshot(full_page=True)
        page.locator("[data-open]").evaluate_all(
            "(all, verb) => all.forEach(el => el.setAttribute('aria-label', verb + ' ' + el.dataset.open))", TASKS[task][1])
        fixed = accessible_names(page)
        row["unique_with_id"] = len(set(fixed)) == 6 and all(
            item["id"] in name for item, name in zip(data["items"], fixed))
        row["pixels_unchanged"] = page.screenshot(full_page=True) == before
    return row


def stationary_click(page, before, after, target, width, height):
    """Rest the pointer on the target, redraw, then click the same coordinates."""
    show(page, '<div id="mount">' + before + "</div>", width, height)
    page.evaluate(LISTEN)
    box = page.evaluate(BOX, target)
    if not box:
        raise Rejected("no target control")
    x, y, w, h = box
    if min(w, h) <= 0 or x < 0 or y < 0 or x + w > width or y + h > height:
        raise Rejected("target starts outside the viewport")
    px, py = math.floor(x + w / 2), math.floor(y + h / 2)
    page.mouse.move(px, py)
    page.mouse.click(px, py)
    if page.evaluate("window.opened") != target:
        raise Rejected("target does not work before the update")
    result = {"target": target, "x": px, "y": py, "initial": box}
    for label, markup in (("unchanged", before), ("longer", after)):
        page.evaluate(REPLACE, before)
        page.evaluate(REPLACE, markup)
        moved = page.evaluate(BOX, target)
        page.mouse.click(px, py)
        hit = page.evaluate("window.opened")
        result[label] = {
            "id": hit, "kind": "same" if hit == target else ("other" if hit else "miss"),
            "dy": round(moved[1] + moved[3] / 2 - (y + h / 2), 2) if moved else None, "after": moved}
    return result


def movement(page, output, task):
    """Lengthen three names above the target at 390px. Which record does the old position open?"""
    before = to_html(output, pointer_data(task, False))
    after = to_html(output, pointer_data(task, True))
    target = pointer_data(task, False)["items"][3]["id"]
    row = stationary_click(page, before, after, target, 390, 844)
    # Control: find the action again by record ID after the update.
    show(page, after, 390, 844)
    page.evaluate(LISTEN)
    page.locator(f'[data-open="{target}"]').click()
    return {**row, "found_by_id": page.evaluate("window.opened") == target}


def contract_failures(page, output, task, data, width, height):
    try:
        markup = to_html(output, data)
    except Rejected as error:
        return {"render": [str(error)]}
    _, verb, exception, _, _, _, _ = TASKS[task]
    show(page, markup, width, height)
    result = page.evaluate(CONTRACT, {"data": data, "verb": verb, "exception": exception})
    failures, target = result["failures"], result["target"]
    page.evaluate(LISTEN)
    page.evaluate("id => document.querySelector('[data-open=\"' + id + '\"]')?.focus()", target)
    page.keyboard.press("Enter")
    if page.evaluate("window.opened") != target:
        failures["enter"] = ["Enter did not open " + target]
    return failures


def repairs(page, output, task):
    """Repeat the pointer replay at 375px with unseen data, and require the original contract too."""
    short, longer = repair_data(task, False), repair_data(task, True)
    row = stationary_click(page, to_html(output, short), to_html(output, longer), short["items"][4]["id"], 375, 812)
    contract = not any(contract_failures(page, output, task, data, 375, 812) for data in (short, longer))
    held_out = not any(contract_failures(page, output, task, worklist(task, view), *VIEWS[view][:2]) for view in HELD_OUT)
    passed = contract and held_out and row["unchanged"]["kind"] == row["longer"]["kind"] == "same"
    return {"passed": passed, "contract": contract, "held_out": held_out, **row}


MEASURES = {"status": status, "emphasis": emphasis, "names": names, "movement": movement, "repairs": repairs}

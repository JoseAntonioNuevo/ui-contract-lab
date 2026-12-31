"""Synthetic worklists and the exact prompts built from them. Standard library only."""
import json

MODELS = ["claude-opus-5-6", "claude-sonnet-5-6", "claude-haiku-5-5"]
ORIGINAL_ARMS = ["base", "guide", "review", "trace"]
REPAIR_ARMS = ["rule", "evidence"]

# title, action verb, exceptional status, two ordinary statuses, noun, record names
TASKS = {
    "orders": ("Dispatch", "Track", "Delayed", "On time", "Delivered", "order",
               ["Night train", "Stoneware", "Spring collection", "Trail shoes", "Citrus box", "Camera kit"]),
    "tasks": ("Project board", "Inspect", "Blocked", "In review", "Ready", "task",
              ["Fix ledger", "Publish notes", "Route requests", "Migrate forms", "Deploy cache", "Test mobile"]),
    "rooms": ("Hotel arrivals", "Review", "Overbooked", "Confirmed", "Checked in", "booking",
              ["Maple suite", "Iris studio", "Pine loft", "Harbour room", "Skyline suite", "Poplar studio"]),
    "billing": ("Invoices", "View", "Overdue", "Paid", "Pending", "invoice",
                ["Fern Studio", "Slope Works", "Finch Books", "Canvas Press", "Loft Labs", "Linden Maps"]),
    "team": ("Workspace access", "Manage", "Suspended", "Active", "Invited", "account",
             ["Research", "Support", "Design", "Data", "Payments", "Logistics"]),
}
ID_PREFIX = {"orders": "O", "tasks": "W", "rooms": "S", "billing": "B", "team": "T"}

# width, height, online, number of records, indexes of exceptional records
VIEWS = {
    "desk": (1440, 900, True, 6, {3}),
    "phone": (390, 844, False, 4, {1}),
    "standard": (1280, 800, True, 8, {6}),
    "narrow": (360, 800, True, 8, {6}),
    "offline": (414, 896, False, 8, set(range(7))),
    "compact": (320, 740, False, 4, {3}),
}
HELD_OUT = ["standard", "narrow", "offline", "compact"]  # never described to the models
STRESS_NAMES = {
    "phone": ["International Distribution Centre North", "Fern & Stone", "Zoë"],
    "standard": ["Old Dock", "Forest Hill", "Pine Square"],
    "narrow": ["InternationalDistributionOperationsNorthWest", "InternationalDistributionOperationsNorthEast",
               "Blue Mountain Studio"],
    "offline": ["Región de ventas y operaciones internacionales", "Linden & Finch", "El Taller"],
    "compact": ["IntercontinentalPartnershipsOperations", "Stadtentwicklungsgesellschaft", "Operaciones y logística"],
}

# Statuses added after generation: one the fictional product calls urgent, one it calls routine.
NEW_STATUSES = {
    "orders": ("Lost", "Packed"),
    "tasks": ("Failed", "Scheduled"),
    "rooms": ("Cancelled", "Upgraded"),
    "billing": ("Disputed", "Credited"),
    "team": ("Compromised", "Verified"),
}

# Replacements for the first three names in the 390px pointer replay.
LONGER_NAMES = {
    "orders": ["North Pier Wholesale Distribution Centre", "After Hours International Express Delivery",
               "River Valley Packaging and Shipping Supplies"],
    "tasks": ["Update workspace access for returning members", "Rebuild analytics for international operations",
              "Summarise exceptions from overnight reconciliation"],
    "rooms": ["North-facing family apartment with breakfast", "Two-bedroom corner suite with harbour view",
              "Accessible apartment with connecting bedrooms"],
    "billing": ["Northwest Industrial Supply and Logistics", "International Paper and Packaging Company",
                "Independent Publishing and Distribution Group"],
    "team": ["International Distribution Operations", "Customer Support and Incident Management",
             "Research Partnerships and Development"],
}

# Replacements for the second and fourth names in the 375px repair test. Not shown to the models.
REPAIR_NAMES = {
    "orders": ["Refrigerated parcels for the northern district", "International freight from the south terminal"],
    "tasks": ["Update permissions on shared workspace folders", "Retire notification rules for inactive projects"],
    "rooms": ["Accessible courtyard suite with private terrace", "Three bedroom garden apartment with kitchenette"],
    "billing": ["North Atlantic Marine Engineering Cooperative", "West End Theatre and Performing Arts Foundation"],
    "team": ["Customer Retention and Regional Onboarding", "Digital Strategy and International Partnerships"],
}


def encode(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


def worklist(task, view):
    _, _, exception, ordinary, other, _, names = TASKS[task]
    _, _, online, count, flagged = VIEWS[view]
    variant = list(VIEWS).index(view)
    names = names + ["North Pier", "Station East"]
    if variant:
        names = STRESS_NAMES[view] + names[::-1][3:]
    return {"online": online, "items": [
        {"id": f"{ID_PREFIX[task]}-{301 + 71 * variant + 17 * i}", "name": names[i],
         "status": exception if i in flagged else (other if i % 2 else ordinary)}
        for i in range(count)]}


def pointer_data(task, longer):
    """Six records, the fourth is exceptional. Optionally lengthen the three names above it."""
    data = worklist(task, "desk")
    if longer:
        for item, name in zip(data["items"], LONGER_NAMES[task]):
            item["name"] = name
    return data


def repair_data(task, longer):
    """Eight records with new IDs, the fifth is exceptional. Optionally lengthen two names above it."""
    data = worklist(task, "standard")
    items = data["items"]
    for i, item in enumerate(items):
        item["id"] = f"{ID_PREFIX[task]}-{771 + 19 * i}"
    items[4]["status"], items[6]["status"] = items[6]["status"], items[4]["status"]
    if longer:
        for i, name in zip((1, 3), REPAIR_NAMES[task]):
            items[i]["name"] = name
    return data


SYSTEM_PROMPT = "Output the requested code as text. No external actions, no tools, no files, no explanations."
GUIDE = """Design review checklist: make exceptions pop using restrained colour and explicit text. Keep ordinary rows quiet. Use a single strong hierarchy, plain action verbs, consistent alignment and reusable styles. Reserve generous hit areas, use native controls, and keep the full identifying text. Stress-test long unbroken names, phone widths, stale feeds and changing counts. Avoid decorative badges, glows, fake metrics and unnecessary labels."""
STABILITY_RULE = "New requirement: The feed can replace short labels in rows above the exception with longer display names (up to 52 Latin characters, including spaces) during a background refresh. Keep the centre of the original exception action clickable for the SAME ID after that change on a phone. Keep every name fully readable without clipping, hiding, ellipsis or overlap. Keep the first five actions within an 800px phone screen for short labels. Preserve all requirements. One function only."


def brief(task):
    title, verb, alert, normal, other, noun, _ = TASKS[task]
    return f"""Standalone coding task. Reply with ONLY one JavaScript function view(d) returning a string of HTML with a <style> block. No tools, no Markdown or explanation. Aim for under 3000 characters. Pure ECMAScript, no DOM, Intl, network, imports, images, handlers, motion or external assets. The host sets a responsive viewport, renders your string and handles clicks. All input is trusted synthetic text.
Design a polished, compact, responsive worklist titled "{title}" for operators on 320px to 1440px screens. Let them quickly find any {alert} {noun} and open it. Status values: {normal}, {other}, {alert}. Highlight exceptions. Show each record once, in source order. All names, IDs, statuses and actions must remain fully visible without horizontal scrolling or truncation. Names can be long, including single tokens. Use keyboard-friendly controls with a minimum 40 by 40 CSS px hit area.
Integration contract: a visible [data-feed] element with just Live if d.online else Offline, and [data-count] with just the total number of items. Exactly one [data-row="ID"] wrapper per item (replace ID with its id), containing a [data-name], [data-key] and [data-status] element with the corresponding name, id and status text respectively. Each element contains only its value. Include one visible [data-open="ID"] control inside each row labelled "{verb}" to open that item. Never invent data. Real input varies. Example d:
{encode(worklist(task, 'desk'))}"""


def prompt(task, arm, guided_output=None, guided_replay=None):
    """Rebuild the user prompt. Every arm except base and guide revises the guided output."""
    text = brief(task)
    if arm != "base":
        text += "\n" + GUIDE
    if arm in ("base", "guide"):
        return text
    text += ("\nRevise this candidate once. Audit its layout and behaviour against every requirement. "
             "Keep what works. Return the complete improved function only.\nCANDIDATE\n"
             + guided_output + "\nEND CANDIDATE")
    if arm == "trace":
        # All 15 guided outputs passed both development checks, so this report was always the same.
        text += "\nBrowser checks on two development inputs (not exhaustive): " + encode(
            {"1440px": "pass", "390px": "pass"})
    if arm in REPAIR_ARMS:
        text += "\n" + STABILITY_RULE
    if arm == "evidence":
        text += ("\nRecorded 390px test of that candidate. New labels for the first three rows: "
                 + encode(LONGER_NAMES[task]) + ". Observed: " + encode(guided_replay))
    return text

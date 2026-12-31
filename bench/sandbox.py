"""Run untrusted model code in QuickJS and lay out its HTML in an offline, sandboxed Chromium."""
import re
from contextlib import contextmanager

import quickjs
from playwright.sync_api import sync_playwright

from fixtures import encode

HEAD = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'; frame-src 'none'"><style>html,body{margin:0}body{font-family:system-ui}</style></head><body>"""
FENCE = re.compile(r"```(?:javascript|js|jsx|html|ecmascript)?\s*\n?(.*?)\s*```", re.S | re.I)
# The host already declares encoding and viewport, so drop redundant copies before the active-markup check.
PASSIVE_META = re.compile(
    r"""<meta\s+(?:charset\s*=\s*["']?utf-8["']?|name\s*=\s*["']?viewport["']?\s+content\s*=\s*["'][^"'<>]*["'])\s*/?>""", re.I)
ACTIVE = re.compile(
    r"<\s*(script|meta|base|frame|iframe|object|embed|link|form)\b|\son[a-z]+\s*=|javascript\s*:", re.I)


class Rejected(Exception):
    """The model output did not produce acceptable passive HTML."""


def to_html(output, data):
    """Evaluate view(data) with no host functions and hard memory, stack and time limits."""
    code = output.strip()
    fenced = FENCE.fullmatch(code)
    if fenced:
        code = fenced.group(1).strip()
    context = quickjs.Context()
    context.set_memory_limit(24_000_000)
    context.set_max_stack_size(600_000)
    context.set_time_limit(0.12)
    try:
        markup = context.eval("'use strict';\n" + code + "\n;view(" + encode(data) + ")")
    except quickjs.JSException as error:
        raise Rejected((str(error).splitlines() or ["JavaScript error"])[0][:130]) from None
    if not isinstance(markup, str) or len(markup) > 180_000:
        raise Rejected("expected an HTML string of reasonable length")
    markup = PASSIVE_META.sub("", markup)
    if ACTIVE.search(markup):
        raise Rejected("active markup outside the rendering contract")
    return markup


@contextmanager
def offline_page():
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(chromium_sandbox=True)
        context = browser.new_context(service_workers="block", offline=True, locale="en-GB",
                                      timezone_id="UTC", reduced_motion="reduce")
        context.route("**/*", lambda route: route.abort())
        page = context.new_page()
        page.set_default_timeout(5000)
        try:
            yield page
        finally:
            context.close()
            browser.close()


def show(page, markup, width, height):
    page.set_viewport_size({"width": width, "height": height})
    page.set_content(HEAD + markup + "</body></html>", wait_until="load")
    page.evaluate("document.fonts.ready.then(() => true)")

"""Run after npm run build. Serve the built assets to Playwright in memory, without a network server."""

import mimetypes
import os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

DIST = Path(__file__).resolve().parents[1] / "dist"
CSP = next(
    line.split(": ", 1)[1]
    for line in (DIST / "_headers").read_text().splitlines()
    if "Content-Security-Policy:" in line
)


def local(route):
    url = urlparse(route.request.url)
    if url.hostname != "lab.invalid":
        route.abort()
        return
    file = (DIST / url.path.lstrip("/")).resolve()
    assert file.is_relative_to(DIST)
    if file.is_dir():
        file = file / "index.html"
    if not file.exists():
        route.fulfill(status=404, body="Missing asset")
        return
    route.fulfill(
        path=file,
        content_type=mimetypes.guess_type(str(file))[0] or "application/octet-stream",
        headers={"Content-Security-Policy": CSP},
    )


def test():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(chromium_sandbox=True)
        for width in [1366, 1024, 390, 320]:
            page = browser.new_page(
                viewport={"width": width, "height": 920}, reduced_motion="reduce"
            )
            page.route("**/*", local)
            page.set_default_timeout(4000)
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on(
                "console",
                lambda m: errors.append(m.text) if m.type == "error" else None,
            )
            page.goto("https://lab.invalid/")
            page.wait_for_selector("#sides [data-open]")
            if "SHOTS" in os.environ:
                page.screenshot(
                    path=f"{os.environ['SHOTS']}/app-{width}.png", full_page=True
                )
            for name in ["severity", "hierarchy", "names", "position"]:
                page.locator(f'[data-case="{name}"]').click()
                page.wait_for_function(
                    "name=>location.hash.startsWith('#'+name+'/')", arg=name
                )
                page.locator("#views label").last.click()
                assert page.locator("#sides [data-side]").count() == 2
                for index in range(page.locator("#fixtures label").count()):
                    page.locator("#fixtures label").nth(index).click()
                    assert page.evaluate(
                        "document.documentElement.scrollWidth<=innerWidth"
                    ), (width, name, index)
                    if name == "position":
                        page.locator("#next").click()
                        page.locator("#next").click()
                        logs = page.locator("#sides .log").all_text_contents()
                        print(width, name, index, logs)
                        assert "O-352" in logs[1]
                        if index == 1:
                            assert "O-352" in logs[0]
                        page.locator("#reset").click()
                    if name == "names":
                        labels = page.locator(
                            '[data-side="repaired"] [data-open]'
                        ).evaluate_all("bs=>bs.map(b=>b.getAttribute('aria-label'))")
                        assert len(set(labels)) == 6
                    if name == "severity" and index == 1:
                        assert "New status" in page.locator("#sides").inner_text()
            if width > 960:
                page.keyboard.press("s")
                assert page.locator("#stage").get_attribute("aria-pressed") == "true"
                page.keyboard.press("s")
            page.locator('a[href="/evidence/"]').click()
            page.wait_for_selector("table")
            assert page.locator("table").count() == 2
            assert page.locator(".repairs tbody tr").count() == 5
            assert page.locator("table:not(.repairs) tbody tr").count() == 4
            repaired = page.locator(".repairs tbody td:nth-child(2)").all_inner_texts()
            assert repaired == ["0/28", "1/28", "20/28", "21/28", "23/28"], repaired
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            assert not errors, errors
            page.close()
        browser.close()


if __name__ == "__main__":
    test()

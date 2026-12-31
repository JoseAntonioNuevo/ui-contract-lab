"""Positive and negative controls for the harness: python -m unittest discover -s bench"""
import unittest

from playwright.sync_api import Error

import recorded
from cases import contract_failures, stationary_click
from fixtures import VIEWS, worklist
from sandbox import HEAD, Rejected, offline_page, to_html

GOOD = """function view(d){return `<style>article{display:flex;flex-wrap:wrap;gap:8px;padding:12px;align-items:center}span{overflow-wrap:anywhere;min-width:0}button{min-width:50px;height:44px}</style>
<div data-feed>${d.online?'Live':'Offline'}</div><b data-count>${d.items.length}</b>
${d.items.map(x=>`<article data-row="${x.id}"><span data-key>${x.id}</span><span data-name>${x.name}</span><span data-status>${x.status}</span><button data-open="${x.id}">Track</button></article>`).join('')}`;}"""
# text to replace, replacement, failure category that must appear
BROKEN = [
    ("height:44px", "height:24px", "size"), ("data-open=", "disabled data-open=", "enter"),
    ("data-open=", "disabled data-open=", "controls"), ('data-open="', 'data-open="X', "controls"),
    ("Track", "Go", "label"), ("overflow-wrap:anywhere", "width:40px;white-space:nowrap;overflow:hidden", "name"),
    ("d.online?", "true?", "feed"), ("d.items.length", "7", "count"), ("data-key", "data-keys", "key"),
    ("data-status", "data-other", "status"), ("display:flex", "width:850px;display:flex", "width"),
    ("data-row", "data-wrong", "rows"), ("height:44px", "height:44px;pointer-events:none", "hit"),
    ("function view", "function typo", "render"),
]


class RecordedData(unittest.TestCase):
    def test_saved_data(self):
        self.assertEqual(recorded.verify(), [])


class Interpreter(unittest.TestCase):
    def rejects(self, code):
        with self.assertRaises(Rejected):
            to_html(code, {})

    def test_limits(self):
        self.rejects("function view(){while(true){}}")
        self.rejects("function view(){const a=[];while(true)a.push(new Array(1e5).fill(1))}")
        self.rejects("function view(){return view()}")

    def test_no_host_access(self):
        for name in ("require", "process", "fetch", "document", "std", "os"):
            self.assertEqual(to_html(f"function view(){{return typeof {name}}}", {}), "undefined")

    def test_active_markup(self):
        for markup in ("<script>1</script>", "<img src=x onerror=alert(1)>", "<iframe></iframe>",
                       '<a href="javascript:1">x</a>', '<meta http-equiv="refresh" content="0">'):
            self.rejects("function view(){return " + repr(markup) + "}")


class Browser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        manager = offline_page()
        cls.page = manager.__enter__()
        cls.addClassCleanup(manager.__exit__, None, None, None)

    def test_contract_accepts_good_layout(self):
        for view, (width, height, *_) in VIEWS.items():
            with self.subTest(view):
                self.assertEqual(contract_failures(self.page, GOOD, "orders", worklist("orders", view), width, height), {})

    def test_contract_detects_each_defect(self):
        for old, new, kind in BROKEN:
            with self.subTest(kind):
                broken = GOOD.replace(old, new)
                self.assertIn(kind, contract_failures(self.page, broken, "orders", worklist("orders", "compact"), 320, 740))

    def test_pointer_outcomes(self):
        def layout(offset):
            return f'<div style="height:{offset}px"></div>' + "".join(
                f'<button data-open="{i}" style="display:block;height:60px;width:80px;margin:0 0 20px">Open</button>' for i in "ABC")
        for offset, kind, opened in ((0, "same", "B"), (80, "other", "A"), (40, "miss", None)):
            with self.subTest(kind):
                result = stationary_click(self.page, layout(0), layout(offset), "B", 390, 844)
                self.assertEqual(result["unchanged"]["kind"], "same")
                self.assertEqual((result["longer"]["kind"], result["longer"]["id"]), (kind, opened))

    def test_scripts_and_network_are_blocked(self):
        page = self.page.context.new_page()
        self.addCleanup(page.close)
        page.set_content(HEAD + "<script>window.ran = true</script></body></html>")
        self.assertIsNone(page.evaluate("window.ran ?? null"))
        with self.assertRaises(Error):
            page.goto("https://example.com/")


if __name__ == "__main__":
    unittest.main()

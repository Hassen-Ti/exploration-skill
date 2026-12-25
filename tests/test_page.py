"""The final page in a real browser. Skipped where Node and Playwright are missing."""

import json
import os
import shutil
import subprocess
import unittest

from test_grid import GOOD, SVG, GridFixture

SCRIPT = r"""
const {chromium} = require('playwright');
(async () => {
  const [live, done] = process.argv.slice(1), errors = [], out = {};
  const browser = await chromium.launch(), page = await browser.newPage();
  page.on('pageerror', e => errors.push(e.message));
  page.on('request', r => /^https?:/.test(r.url()) && errors.push('loads ' + r.url()));
  const cards = () => page.$$eval('.card h4', l => l.map(e => e.textContent));
  await page.goto('file://' + live);
  out.live = [await page.$$eval('#map button.c', l => l.length), await page.isVisible('#cat')];
  await page.goto('file://' + done);
  out.squares = await page.$$eval('#map button.c', l => l.length);
  out.all = await cards();
  out.pictures = await page.$$eval('.card img', l => l.map(i => i.src.slice(0, 18)));
  out.raw = await page.$$eval('#cat svg, #cat script, #idea svg', l => l.length);
  await page.fill('#bar input', 'LÓGIN');
  out.search = await cards();
  await page.fill('#bar input', 'nothing like this');
  out.none = [await cards(), await page.textContent('#shown')];
  await page.fill('#bar input', '');
  await page.selectOption('#bar select >> nth=0', 'Money');
  out.filter = await cards();
  await page.selectOption('#bar select >> nth=0', '');
  await page.selectOption('#bar select >> nth=1', 'q');
  out.best = (await cards())[0];
  await page.click('#map button.c >> nth=1');
  out.panel = await page.textContent('#idea');
  out.errors = errors;
  console.log(JSON.stringify(out));
  await browser.close();
})().catch(e => { console.error(e.message); process.exit(1); });
"""


def browser_ready():
    return shutil.which("node") and subprocess.run(
        ["node", "-e", "require('playwright')"], capture_output=True).returncode == 0


@unittest.skipUnless(browser_ready(), "needs Node and Playwright")
class TestPageInABrowser(GridFixture):
    init_args = ("--rounds", "2", "--cells", "4", "--draw", "1")

    def test_the_heatmap_and_the_catalogue_work(self):
        self.draw(4, family="Money")
        live = os.path.join(self.tmp.name, "live.html")
        shutil.copy(os.path.join(self.run_dir, "grid.html"), live)
        rnd = self.propose(["<b>bold</b>", "login 2", "login 3", "login 4"], family="Login")
        best = self.check(rnd, 4, value=3, status="confirmed", evidence=GOOD, how="tested",
                          recognised="reference: ISO 5807")
        self.applied(rnd, [self.check(rnd, 1), self.check(rnd, 2), self.check(rnd, 3), best])
        batch = self.ok("next", self.run_dir)["batches"][0]
        with open(os.path.join(self.run_dir, "drawings", f"{batch}.md"), "w", encoding="utf-8") as handle:
            handle.write(f"## K{rnd}.4\n" + SVG % '<rect width="9" height="9"/>')
        self.ok("drawings", self.run_dir)
        self.ok("finalize", self.run_dir)
        done = subprocess.run(["node", "-e", SCRIPT, live, os.path.join(self.run_dir, "grid.html")],
                              capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        out = json.loads(done.stdout)
        self.assertEqual(out["errors"], [])
        self.assertEqual(out["live"], [4, False])
        self.assertEqual((out["squares"], len(out["all"])), (8, 8))
        self.assertIn("<b>bold</b>", out["all"])  # shown as text
        self.assertEqual((out["pictures"], out["raw"]), (["data:image/svg+xml"], 0))
        self.assertEqual(sorted(out["search"]), ["<b>bold</b>", "login 2", "login 3", "login 4"])
        self.assertEqual(out["none"][0], [])
        self.assertIn("Nothing matches", out["none"][1])
        self.assertEqual(len(out["filter"]), 4)
        self.assertEqual(out["best"], "login 4")
        for text in ("entry 01 2", "the total keeps its cents", "Read directly", "Not known"):
            self.assertIn(text, out["panel"])


if __name__ == "__main__":
    unittest.main()

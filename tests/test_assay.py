"""The rules of the site, enforced. A push that breaks one does not go live."""
import datetime as dt, json, pathlib, sys, unittest
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import update  # noqa: E402

PICKS = json.loads((ROOT / "site/picks.json").read_text())
LOG = json.loads((ROOT / "site/log.json").read_text())
KEEP = [p for p in PICKS if p["verdict"] == "keep"]
FIRST = "2026-12-21"
SHELVES = {"Finance", "Accounting", "Strategy", "Negotiation", "Marketing", "Operations", "Pharma", "Thinking", "Writing", "Career",
           "Documents", "Research", "Money", "Video", "Design", "AI coding", "Images", "Voice"}


class Site(unittest.TestCase):
    def test_every_entry_is_complete(self):
        for p in PICKS:
            with self.subTest(p.get("id")):
                need = ["id", "name", "section", "shelf", "verdict", "what", "repo", "url", "since", "updated", "people", "added"]
                need += ["use", "catch", "proof", "proofNote", "effort", "jobs"] if p["verdict"] == "keep" else ["why"]
                self.assertEqual([k for k in need if not p.get(k)], [])
                self.assertIn(p["section"], {"business", "general", "content"})
                self.assertIn(p["verdict"], {"keep", "watch", "reject"})
                self.assertIn(p["shelf"], SHELVES)
                self.assertIn(p.get("proof", "read"), {"tested", "team", "read"})
                self.assertIn(p.get("effort", "easy"), {"easy", "medium", "hard"})
                self.assertRegex(p["id"], r"^[a-z0-9-]+$")
                self.assertNotIn(p["id"], {"top", "method", "tools", "business", "general", "content"})
                self.assertRegex(p["repo"], r"^[\w.-]+/[\w.-]+$")
                self.assertTrue(p["url"].startswith("https://github.com/" + p["repo"]))
                dt.date.fromisoformat(p["added"])
                for k in ("what", "use", "catch", "proofNote", "why"):
                    self.assertLessEqual(len(p.get(k, "")), 170, k)

    def test_ids_are_unique(self):
        self.assertEqual([i for i, n in Counter(p["id"] for p in PICKS).items() if n > 1], [])

    def test_no_em_dashes(self):
        for f in ("site/picks.json", "site/log.json", "site/index.html"):
            self.assertNotIn("\u2014", (ROOT / f).read_text(), f)

    def test_shelves_stay_short(self):
        n = Counter("pharma" if p["shelf"] == "Pharma" else p["section"] for p in KEEP)
        for k, v in n.items():
            self.assertLessEqual(v, 5 if k == "pharma" else 10, k)

    def test_at_most_three_passes_a_week(self):
        weeks = Counter(dt.date.fromisoformat(p["added"]).isocalendar()[:2] for p in KEEP if p["added"] > FIRST)
        self.assertTrue(all(n <= 3 for n in weeks.values()), weeks)

    def test_log_points_at_real_tools(self):
        ids = {p["id"] for p in PICKS}
        self.assertEqual([l["date"] for l in LOG], sorted((l["date"] for l in LOG), reverse=True))
        for l in LOG:
            self.assertTrue(set(l["ids"]) <= ids and l["note"])


class Upkeep(unittest.TestCase):
    today = dt.date(2026, 12, 21)
    good = dict(license={"spdx_id": "MIT"}, archived=False, fork=False, created_at="2026-01-01T00:00:00Z",
                pushed_at="2026-12-20T00:00:00Z", open_issues_count=3, description="x")

    def test_automatic_checks(self):
        self.assertTrue(update.clears(self.good, self.today))
        for bad in (dict(license=None), dict(license={"spdx_id": "NOASSERTION"}), dict(archived=True), dict(fork=True),
                    dict(created_at="2026-11-20T00:00:00Z"), dict(pushed_at="2026-05-01T00:00:00Z"), dict(open_issues_count=0), dict(description=None)):
            self.assertFalse(update.clears({**self.good, **bad}, self.today), bad)

    def test_an_outage_never_erases_what_we_know(self):
        old = {"a/b": {"updated": "2026-12-01"}}
        self.assertEqual(update.refresh(["a/b"], old, lambda _: (0, None)), old)
        self.assertEqual(update.refresh(["a/b"], old, lambda _: (404, None)), {"a/b": {"updated": "2026-12-01", "missing": True}})

    def test_refresh_reads_the_last_commit(self):
        def fetch(path):
            return (200, [{"commit": {"committer": {"date": "2026-12-19T01:00:00Z"}}}]) if "commits" in path else (200, {**self.good, "archived": True})
        self.assertEqual(update.refresh(["a/b"], {}, fetch), {"a/b": {"updated": "2026-12-19", "archived": True}})

    def test_search_skips_known_projects(self):
        items = [{**self.good, "full_name": "New/One"}, {**self.good, "full_name": "Old/One"}]
        got = update.search({"old/one"}, self.today, lambda _: (200, {"items": items}), pause=0)
        self.assertEqual(list(got), ["New/One"])


if __name__ == "__main__":
    unittest.main()

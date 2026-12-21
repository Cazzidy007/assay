"""Daily upkeep. No AI, no dependencies, no keys beyond GitHub's own.

1. Refreshes site/status.json: when each listed project was last updated, and whether it was archived or removed.
2. Refreshes data/candidates.json: projects that clear the automatic checks and are waiting for a real look.
   Nothing here ever reaches the site by itself. A verdict has to be written first.
"""
import datetime as dt, json, os, pathlib, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
PICKS, STATUS, CANDIDATES = ROOT / "site/picks.json", ROOT / "site/status.json", ROOT / "data/candidates.json"
MIN_AGE, MAX_IDLE = 60, 183  # days

QUERIES = {
    "business": ["topic:financial-modeling", "topic:marketing-analytics", "topic:operations-research", "topic:pricing",
                 "topic:competitive-intelligence", "claude skills business", "agent skills finance", "excel automation ai"],
    "pharma": ["topic:pharmacometrics", "topic:pharmacokinetics", "topic:health-economics", "topic:pharmaverse",
               "clinical trials mcp", "drug development agent skills"],
    "general": ["topic:claude-skills", "topic:agent-skills productivity", "topic:resume", "topic:personal-knowledge-management",
                "topic:document-conversion"],
    "content": ["topic:ai-video", "topic:video-editing ai", "topic:text-to-speech", "topic:presentation ai", "topic:vibe-coding"],
}


def get(path):
    """(status, body). A missing project is an answer, not an error."""
    req = urllib.request.Request("https://api.github.com" + path, headers={
        "Accept": "application/vnd.github+json", "User-Agent": "assay",
        **({"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]} if os.environ.get("GITHUB_TOKEN") else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, None
    except (urllib.error.URLError, TimeoutError, ValueError):
        return 0, None


def days(iso, today):
    return (today - dt.date.fromisoformat(iso[:10])).days


def refresh(repos, old, fetch=get):
    """Keep yesterday's answer whenever GitHub does not give a clear new one."""
    out = {}
    for r in sorted(repos):
        was = old.get(r, {})
        code, info = fetch(f"/repos/{r}")
        if code == 404:
            out[r] = {**was, "missing": True}
            continue
        if code != 200:
            out[r] = was
            continue
        _, commits = fetch(f"/repos/{r}/commits?per_page=1")
        try:
            updated = commits[0]["commit"]["committer"]["date"][:10]
        except (TypeError, KeyError, IndexError):
            updated = was.get("updated", info["pushed_at"][:10])
        out[r] = {"updated": updated, **({"archived": True} if info.get("archived") else {})}
    return out


def clears(repo, today):
    """The automatic half of the checks: licensed, alive, not brand new, and used by someone."""
    lic = (repo.get("license") or {}).get("spdx_id")
    return (bool(lic) and lic != "NOASSERTION" and not repo["archived"] and not repo["fork"]
            and days(repo["created_at"], today) >= MIN_AGE and days(repo["pushed_at"], today) <= MAX_IDLE
            and repo.get("open_issues_count", 0) > 0 and bool(repo.get("description")))


def search(known, today, fetch=get, pause=2.5):
    found = {}
    since = (today - dt.timedelta(days=45)).isoformat()
    for section, queries in QUERIES.items():
        floor = 20 if section == "pharma" else 300  # good pharma tools have small audiences
        for q in queries:
            code, body = fetch("/search/repositories?" + urllib.parse.urlencode(
                {"q": f"{q} stars:>={floor} pushed:>={since}", "sort": "updated", "per_page": 30}))
            time.sleep(pause)
            if code != 200:
                continue
            for r in body.get("items", []):
                if r["full_name"].lower() not in known and r["full_name"] not in found and clears(r, today):
                    found[r["full_name"]] = {"repo": r["full_name"], "section": section, "about": r["description"][:240],
                                             "license": r["license"]["spdx_id"], "since": r["created_at"][:10]}
    return found


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    picks = json.loads(PICKS.read_text())
    old = json.loads(STATUS.read_text())["repos"] if STATUS.exists() else {}
    repos = {p["repo"] for p in picks}
    status = refresh(repos, old)
    STATUS.write_text(json.dumps({"checked": today.isoformat(), "repos": status}, indent=1) + "\n")

    queue = json.loads(CANDIDATES.read_text()) if CANDIDATES.exists() else {"seen": [], "waiting": []}
    known = {r.lower() for r in repos} | {r.lower() for r in queue["seen"]}
    fresh = search(known, today)
    waiting = {c["repo"]: c for c in queue["waiting"] if c["repo"].lower() not in known}
    for name, c in fresh.items():
        waiting.setdefault(name, {**c, "found": today.isoformat()})
    queue["waiting"] = sorted(waiting.values(), key=lambda c: c["found"], reverse=True)[:120]
    CANDIDATES.write_text(json.dumps(queue, indent=1, ensure_ascii=False) + "\n")
    gone = [r for r, s in status.items() if s.get("missing") or s.get("archived")]
    print(f"{len(status)} projects refreshed, {len(gone)} archived or missing {gone}, {len(queue['waiting'])} waiting for a look")


if __name__ == "__main__":
    main()

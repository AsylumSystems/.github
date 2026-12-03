"""Generate the organisation profile index using only the standard library."""
import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ORG = "AsylumSystems"
PRIVATE = False
EXPECTED = ORG + "/.github"
README = Path(__file__).resolve().parents[1] / "profile" / "README.md"
START = "<!-- INDEX:START -->"
END = "<!-- INDEX:END -->"
GROUPS = {
    "ai": "AI & agents",
    "homelab": "Homelab & infrastructure",
    "security": "Security",
    "gaming": "Gaming",
    "website": "Web & dashboards",
    "tools": "Tools & utilities",
    "finance": "Personal administration",
    "uncategorised": "Uncategorised"
}
OVERRIDES = {}

def escape(value):
    value = html.escape(" ".join((value or "").split()), quote=False)
    return re.sub(r"([\\|\x60*_\[\]!~])", r"\\\1", value).replace("@", "&#64;") or "—"

def collect(rows):
    selected = []
    for r in rows:
        if r.get("owner", {}).get("login", "").casefold() != ORG.casefold():
            continue
        if not PRIVATE and (r.get("visibility") != "public" or r.get("private") is not False):
            continue
        if r.get("visibility") not in {"public", "private", "internal"}:
            continue
        name = r.get("name", "")
        if name.casefold() in {".github", ".github-private"} or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            continue
        if not r.get("disabled"):
            selected.append(r)
    return sorted(selected, key=lambda r: r["name"].casefold())

def category(r):
    for topic in GROUPS:
        if topic != "uncategorised" and topic in (r.get("topics") or []):
            return topic
    return OVERRIDES.get(r["name"], "uncategorised")

def table(rows):
    if not rows:
        return "No projects to list."
    result = ["| Repository | Description | Visibility | Last push (UTC) |",
              "| --- | --- | --- | --- |"]
    for r in rows:
        name = r["name"]
        date = (r.get("pushed_at") or "")[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
            date = "—"
        result.append(f'| [{name}](https://github.com/{ORG}/{name}) | {escape(r.get("description"))} | {r["visibility"].title()} | {date} |')
    return "\n".join(result)

def render(rows):
    repos = collect(rows)
    active = [r for r in repos if not r.get("archived")]
    archived = [r for r in repos if r.get("archived")]
    if not PRIVATE and not repos:
        return "## Public projects\n\nNo public projects to list yet.\n\n_Automatically maintained from public GitHub repository metadata. The profile repository is excluded._"
    recent = sorted(active, key=lambda r: r.get("pushed_at") or "", reverse=True)[:5]
    sections = ["## Recently active", table(recent), "## Repository directory",
                f"{len(active)} active projects · {len(archived)} archived"]
    for topic, title in GROUPS.items():
        subset = [r for r in active if category(r) == topic]
        if subset:
            sections.extend([f"### {title}", table(subset)])
    sections.extend(["## Archived projects", table(archived) if archived else "No archived projects.",
                     "_Automatically maintained from GitHub repository metadata. Profile repositories are excluded._"])
    return "\n\n".join(sections)

def fetch():
    if os.environ.get("GITHUB_REPOSITORY") != EXPECTED:
        raise RuntimeError("Wrong profile repository")
    token = os.environ.get("INDEX_TOKEN") if PRIVATE else None
    if PRIVATE and not token:
        raise RuntimeError("Private metadata credential missing; existing index preserved")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AsylumSystems-profile-index",
               "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token
    rows = []
    for page in range(1, 1001):
        visibility = "all" if PRIVATE else "public"
        url = f"https://api.github.com/orgs/{ORG}/repos?type={visibility}&per_page=100&page={page}&sort=full_name&direction=asc"
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected repository API response")
        rows.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Pagination limit reached; existing index preserved")
    if PRIVATE and not any(r.get("name") == ".github-private" and r.get("visibility") == "private" for r in rows):
        raise RuntimeError("Private profile missing from results; check app access and visibility")
    return rows

def replace_index(original, index):
    if original.count(START) != 1 or original.count(END) != 1:
        raise RuntimeError("Expected exactly one pair of index markers")
    prefix, remainder = original.split(START)
    if END not in remainder:
        raise RuntimeError("Index markers out of order")
    _, suffix = remainder.split(END)
    return prefix + START + "\n\n" + index + "\n\n" + END + suffix

def self_test():
    public = {"owner": {"login": ORG}, "name": "sample", "visibility": "public",
              "private": False, "description": "<script> | [x] @user", "topics": ["ai"],
              "pushed_at": "2026-01-01T00:00:00Z"}
    secret = dict(public, name="not-public", visibility="private", private=True)
    other = dict(public, name="foreign", owner={"login": "Other"})
    archived = dict(public, name="old", archived=True)
    rendered = render([public, secret, other, archived])
    assert "sample" in rendered and "foreign" not in rendered
    assert ("not-public" in rendered) == PRIVATE
    assert "&lt;script&gt;" in rendered and "&#64;user" in rendered
    assert "Archived projects" in rendered and "old" in rendered
    assert category(public) == "ai"
    assert replace_index("head\n" + START + "\nold\n" + END + "\ntail", "new") == "head\n" + START + "\n\nnew\n\n" + END + "\ntail"
    print("Index self-tests passed")

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    elif not sys.argv[1:]:
        data = fetch()
        original = README.read_text(encoding="utf-8")
        updated = replace_index(original, render(data))
        if updated != original:
            README.write_text(updated, encoding="utf-8")
    else:
        raise SystemExit("Usage: generate.py [--self-test]")

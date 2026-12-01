"""CAT-83a: a pull request that changes the text of a content page raises the page's lastmod.

Usage: lastmod_check.py <base commit>, in the repository. Compares HEAD with its merge base with <base commit>. The
pages and the front matter keys that are no text come from seo_rules.json next to this file (CI-5). A page passes when
its lastmod, or for a post without one its date, is on or after the author date of the newest commit in
<base commit>..HEAD that changed it. Prints one finding per line and exits 1 on any. Standard library only.
"""
import json
import os
import re
import subprocess
import sys

CONTENT = "catalog/site/content/"
RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seo_rules.json")


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def split(source):
    """(front matter, body) of a content file."""
    m = re.match(r"---\n(.*?\n)---\n(.*)\Z", source, re.DOTALL)
    return (m[1], m[2]) if m else ("", source)


def text(source, ignore):
    """The file without the ignored front matter keys, their lines and the front matter's comment lines."""
    front, body = split(source)
    kept, skip = [], False
    for line in front.splitlines():
        if line.startswith("#"):
            continue
        key = re.match(r"([A-Za-z_]+):", line)
        if key:
            skip = key[1] in ignore
        if not skip:
            kept.append(line)
    return kept, body


def day(source):
    """The front matter's lastmod, else its date, as YYYY-MM-DD; None without one."""
    front = split(source)[0]
    for key in ("lastmod", "date"):
        m = re.search(rf"(?m)^{key}: *[\"']?([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})", front)
        if m:
            return m[1]
    return None


def check(base, rules):
    out = []
    fields = git("diff", "--name-status", "-M", "-z", f"{base}...HEAD", "--", CONTENT).split("\0")[:-1]
    fork = git("merge-base", base, "HEAD").strip()
    while fields:
        status = fields.pop(0)
        old = fields.pop(0)
        path = fields.pop(0) if status[0] in "RC" else old
        if status == "D" or not re.fullmatch(rules["pages"], path.removeprefix(CONTENT)):
            continue
        new = git("show", f"HEAD:{path}")
        if status != "A" and text(git("show", f"{fork}:{old}"), rules["ignore"]) == text(new, rules["ignore"]):
            continue
        # The author date stays through a rebase; HEAD's own when only a merge commit changed the file.
        dates = git("log", "--no-merges", "--format=%as", f"{base}..HEAD", "--", path).split()
        changed = max(dates or git("log", "-1", "--format=%as", "HEAD").split())
        has = day(new)
        if has is None or has < changed:
            out.append(f"CAT-83a: {path}: text changed on {changed}, lastmod or date is {has or 'missing'}; "
                       f"set lastmod: {changed} or later")
    return out


if __name__ == "__main__":
    with open(RULES, encoding="utf-8") as f:
        findings = check(sys.argv[1], json.load(f)["content"])
    for finding in findings:
        print(finding)
    sys.exit(1 if findings else 0)

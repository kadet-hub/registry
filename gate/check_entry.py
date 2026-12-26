"""Checks on a pull request's entry and the generator manifest (GI-2, REG-*, REC-1 to REC-3, QA-1, QA-1a, QA-2, QA-5).

Runs in the sandbox image (yaml, jsonschema, packaging). Three steps, each
reading only files the gate wrote and printing findings, exit 1 on any:

  files    --event E --files F --policy P --out O
           GI-2 on the changed files; writes the validated entry path or "".
  entry    --event E --head H --base B --reserved R --policy P --out O
           GI-1/QA-5 schema, layout, REG-2/3/5/6/8/9, REC-1/3; writes entry.json.
  manifest --event E --entry J --manifest M --policy P [--root-license L] --security-md S --private-reporting R --security-text T
           QA-5 schema, REG-4, CMP-3, SEC-7, name match, QA-1, QA-1a, QA-2, REG-10.
"""

import argparse
import ast
import json
import os
import re
import sys

import jsonschema
import yaml
from packaging.specifiers import InvalidSpecifier, SpecifierSet

KAPITAN = "0.36.3"
RENOVATE_BOT = 29139614
ENTRY_PATH = re.compile(r"^(?:generators|recipes)/([a-z][a-z0-9-]{1,38})\.yaml$")
RECIPES_REPO = "https://github.com/kadet-hub/recipes.git"
NAME = re.compile(r"^[a-z][a-z0-9-]{1,38}$")
TAG = re.compile(r"^(?P<prefix>[A-Za-z0-9._-]*?)v?(?P<version>\d+\.\d+\.\d+)$")
# Same layout the Renovate regex manager relies on (REG-7).
LAYOUT = re.compile(r"repo: https://\S+\n\s+path: \S+\n\s+tag: \S+\n\s+sha: [0-9a-f]{40}")
MAX_ENTRY = 64 * 1024


def lines(path):
    with open(path, encoding="utf-8") as f:
        return [ln.split("#", 1)[0].strip() for ln in f if ln.split("#", 1)[0].strip()]


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def schema_errors(data, schema_path):
    validator = jsonschema.Draft202012Validator(load_json(schema_path))
    return [f"{'/'.join(map(str, e.absolute_path)) or '<root>'}: {e.message[:200]}" for e in validator.iter_errors(data)]


def actor(event, policy):
    pr = event["pull_request"]
    author = pr["user"]["id"]
    maintainers = {int(x) for x in lines(os.path.join(policy, "maintainers.txt"))}
    same_repo = pr["head"]["repo"] is not None and pr["head"]["repo"]["full_name"] == pr["base"]["repo"]["full_name"]
    return author, author in maintainers, author == RENOVATE_BOT and same_repo


def squash(name):
    return name.replace("-", "").replace("_", "")


def distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


# GI-2a: files a Renovate pull request may change instead of an entry.
RENOVATE_PINS = re.compile(r"(sandbox|\.clusterfuzzlite)/Dockerfile|(sandbox|sandbox/krab|scan|\.clusterfuzzlite)/requirements\.(in|txt)|scan/static-scan"
                           r"|sandbox/gopclntab/check|demo/image\.env|demo/src/kadet_try/__init__\.py|catalog/playground/package(-lock)?\.json"
                           r"|sandbox/gitlab-ci\.yml|\.github/workflows/[^/]+\.yml|\.github/actions/[^/]+/action\.yml")


def step_files(a):
    """GI-2: which entry this pull request is about, if any."""
    event = load_json(a.event)
    _, maintainer, renovate = actor(event, a.policy)
    with open(a.files, encoding="utf-8") as f:
        files = [json.loads(line) for line in f if line.strip()]
    findings = []
    dirs = ("generators/", "recipes/")
    entries = [f for f in files if f["filename"].startswith(dirs) or (f.get("previous_filename") or "").startswith(dirs)]
    pins = renovate and files and all(f["status"] == "modified" and RENOVATE_PINS.fullmatch(f["filename"]) for f in files)
    if not maintainer and not pins:
        if len(files) != 1 or len(entries) != 1:
            other = ", ".join(f["filename"][:100] for f in files if f not in entries)
            findings.append(f"GI-2: a pull request from a non-maintainer changes exactly one entry file; it also changes {other or 'nothing else'}")
        elif entries[0]["status"] not in ("added", "modified"):
            findings.append(f"GI-2: {entries[0]['status']} entries are maintainer pull requests")
    if len(entries) > 1:
        findings.append("GI-2: one entry per pull request")
    path = ""
    if not findings and entries:
        e = entries[0]
        if e["status"] == "removed":
            path = "removed:" + e["filename"]
        elif e["status"] == "renamed":
            findings.append("GI-2: renaming an entry is a removal plus a new entry")
        elif not ENTRY_PATH.match(e["filename"]):
            findings.append(f"REG-2: entry path must match generators/<name>.yaml or recipes/<name>.yaml: {e['filename'][:100]!r}")
        else:
            path = e["filename"]
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(path)
    return findings


def step_entry(a):
    event = load_json(a.event)
    author, maintainer, renovate = actor(event, a.policy)
    with open(a.path_file, encoding="utf-8") as f:
        path = f.read().strip()
    reserved_main = set(lines(os.path.join(a.base, "policy", "reserved-names.txt")))
    if path.startswith("removed:"):
        # REG-9: a removal reserves the name in the same pull request.
        name = ENTRY_PATH.match(path[len("removed:"):]).group(1)  # ty: ignore[missing-union-attribute]
        reserved_head = set(lines(a.reserved)) if os.path.exists(a.reserved) else set()
        with open(a.out, "w", encoding="utf-8") as f:
            json.dump({"removed": name}, f)
        return [] if name in reserved_head else [f"REG-9: removing {name} must add it to policy/reserved-names.txt"]
    name = ENTRY_PATH.match(path).group(1)  # ty: ignore[missing-union-attribute]
    kind = os.path.dirname(path)
    if os.path.getsize(a.head) > MAX_ENTRY:
        return ["GI-1: entry file too large"]
    try:
        with open(a.head, encoding="utf-8") as f:
            text = f.read()
        entry = yaml.safe_load(text)
    except (UnicodeDecodeError, yaml.YAMLError) as e:
        return [f"GI-1: entry is not YAML: {str(e)[:200]}"]
    findings = [f"QA-5: entry: {e}" for e in schema_errors(entry, os.path.join(a.policy, "entry.schema.json"))]
    if findings:
        return findings
    if not LAYOUT.search(text):
        findings.append("REG-7: entry source must list repo, path, tag, sha in this order")
    if name in reserved_main:
        findings.append(f"REG-2: {name} is reserved")
    base_path = os.path.join(a.base, path)
    old = None
    if os.path.exists(base_path):
        with open(base_path, encoding="utf-8") as f:
            old = yaml.safe_load(f)
    tag = TAG.match(entry["source"]["tag"])
    src = entry["source"]
    if kind == "recipes" and (src["repo"], src["path"], src["tag"], entry.get("exceptions")) \
            != (RECIPES_REPO, name, f"{name}-v{tag.group('version')}", []):  # ty: ignore[missing-union-attribute]
        findings.append(f"REC-1: a recipe entry sets source.repo {RECIPES_REPO}, source.path {name}, source.tag {name}-vX.Y.Z and exceptions []")
    if old is None:
        if kind == "recipes" and not maintainer:
            findings.append("REC-3: a new recipe entry is a maintainer pull request")
        others = {os.path.splitext(n)[0] for n in os.listdir(os.path.join(a.base, kind))} \
            if os.path.isdir(os.path.join(a.base, kind)) else set()
        for other in sorted(others | reserved_main):
            if squash(other) == squash(name):
                findings.append(f"REG-3: {name} equals {other} without separators")
            elif distance(other, name) == 1:
                print(f"review: REG-3: {name} is one edit away from {other}")
    else:
        if not (maintainer or renovate or author in old["owners"]):
            findings.append("REG-5: a change to an entry is authored by an owner, a maintainer or Renovate")
    if not maintainer and (entry.get("advisories") or {}) != ((old or {}).get("advisories") or {}):
        findings.append("INC-1: advisories change only in a maintainer pull request")
    if old is not None:
        if not maintainer and any((entry.get("yanked") or {}).get(v) != reason for v, reason in (old.get("yanked") or {}).items()):
            findings.append("INC-1a: only a maintainer removes a yank or changes its reason")
        if not maintainer and (old["source"]["repo"], old["source"]["path"]) != (entry["source"]["repo"], entry["source"]["path"]):
            findings.append("REG-8: only a maintainer changes source.repo or source.path")
        old_tag = TAG.match(old["source"]["tag"])
        if (old["source"]["tag"], old["source"]["sha"]) == (entry["source"]["tag"], entry["source"]["sha"]):
            pass  # not a bump: yanked, advisories, exceptions or owners changed
        elif old_tag.group("prefix") != tag.group("prefix"):  # ty: ignore[missing-union-attribute]
            findings.append("REG-6: the tag prefix must not change")
        elif tuple(map(int, tag.group("version").split("."))) <= tuple(map(int, old_tag.group("version").split("."))):  # ty: ignore[missing-union-attribute]
            findings.append(f"REG-6: {tag.group('version')} is not newer than {old_tag.group('version')}")  # ty: ignore[missing-union-attribute]
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump({"name": name, "new": old is None, "version": tag.group("version"), **entry["source"],  # ty: ignore[missing-union-attribute]
                   "owners": entry["owners"], "exceptions": entry.get("exceptions", []),
                   "previous_sha": old["source"]["sha"] if old else None}, f)
    return findings


FENCE = re.compile(r"^(```|~~~)[^\n]*\n(.*?)^\1", re.MULTILINE | re.DOTALL)
HEADING = re.compile(r"^#{1,6}\s.*$", re.MULTILINE)
LICENSE_HEAD = 4096


def read_text(path, limit=None):
    if not os.path.isfile(path) or os.path.islink(path):
        return None
    with open(path, "rb") as f:
        return f.read(limit).decode("utf-8", errors="replace")


def quality(tree, manifest, entry, root_license, policy):
    """QA-1, QA-1a and QA-2 on the fetched tree."""
    findings = []
    readme = read_text(os.path.join(tree, "README.md"))
    if readme is None:
        findings.append("QA-1: README.md missing")
    elif not any("parameters:" in m.group(2) for m in FENCE.finditer(readme)):
        findings.append("QA-1: README.md has no inventory example (a fenced block with parameters:)")
    version = re.search(r"(\d+\.\d+\.\d+)$", entry["tag"]).group(1)  # ty: ignore[missing-union-attribute]
    changelog = read_text(os.path.join(tree, "CHANGELOG.md"))
    entry_line = re.compile(rf"(?<![\w.])v?{re.escape(version)}(?![\w.-])")
    if changelog is None:
        findings.append("QA-1: CHANGELOG.md missing")
    elif not any(entry_line.search(h) for h in HEADING.findall(changelog)):
        findings.append(f"QA-1: CHANGELOG.md has no heading for {version}")
    init = read_text(os.path.join(tree, "__init__.py"))
    try:
        body = ast.parse(init).body if init is not None else []
    except (SyntaxError, MemoryError, RecursionError) as e:
        body = []
        findings.append(f"QA-1a: __init__.py does not parse: {str(e)[:200]}")
    for node in body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__version__" for t in node.targets) \
                and not (isinstance(node.value, ast.Constant) and node.value.value == version):
            findings.append(f"QA-1a: __init__.py sets __version__ to {ast.get_source_segment(init, node.value)[:100]!r}, the tag is {version}")  # ty: ignore[not-subscriptable]
            break
    text = read_text(os.path.join(tree, "LICENSE"), LICENSE_HEAD)
    if text is None and root_license:
        text = read_text(root_license, LICENSE_HEAD)
    if text is None:
        findings.append("QA-1: LICENSE missing in the generator directory and the repository root")
    allowed = dict(ln.split(None, 1) for ln in lines(os.path.join(policy, "licenses.txt")))
    if manifest["license"] not in allowed:
        findings.append(f"QA-2: license {manifest['license']} is not on policy/licenses.txt")
    elif text is not None and not re.search(allowed[manifest["license"]], " ".join(text.split())):
        findings.append(f"QA-2: LICENSE does not read as {manifest['license']}")
    return findings


CONTACT = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}|confidential", re.IGNORECASE)
SECURITY_HEAD = 64 * 1024


def security(entry, security_md, private_reporting, security_text):
    """REG-10 on what gate/run found: SECURITY.md paths, "true" when private vulnerability reporting is on
    (github.com), and the text of the commit's SECURITY.md (gitlab.com)."""
    if not entry["new"] and entry["previous_sha"] == entry["sha"]:
        return []  # no new commit, e.g. a yank: the source repository must not hold it up (INC-1)
    findings = []
    found = (read_text(security_md) or "").strip()
    if not found:
        findings.append("REG-10: no SECURITY.md at the root, in .github/ or docs/ of the commit, or in the owner's .github repository")
    if entry["repo"].startswith("https://github.com/"):
        if (read_text(private_reporting) or "").strip() != "true":
            findings.append("REG-10: private vulnerability reporting is not enabled on the source repository, or could not be read")
    elif found and not CONTACT.search(read_text(security_text, SECURITY_HEAD) or ""):
        findings.append("REG-10: SECURITY.md names no private contact, a mail address or confidential issues")
    return findings


def step_manifest(a):
    event = load_json(a.event)
    author, _, _ = actor(event, a.policy)
    entry = load_json(a.entry)
    if not os.path.isfile(a.manifest) or os.path.islink(a.manifest):
        return ["QA-5: kapitan-generator.yaml missing in the generator directory"]
    with open(a.manifest, encoding="utf-8") as f:
        try:
            manifest = yaml.safe_load(f)
        except (UnicodeDecodeError, yaml.YAMLError) as e:
            return [f"QA-5: manifest is not YAML: {str(e)[:200]}"]
    findings = [f"QA-5: manifest: {e}" for e in schema_errors(manifest, os.path.join(a.policy, "manifest.schema.json"))]
    if findings:
        return findings
    if manifest["name"] != entry["name"]:
        findings.append(f"REG-2: manifest name {manifest['name']} differs from entry {entry['name']}")
    if entry["new"]:
        if author not in manifest["owners"]:
            findings.append("REG-4: the author of a new entry is listed in the manifest's owners")
        if sorted(manifest["owners"]) != sorted(entry["owners"]):
            findings.append("REG-4: entry owners equal the manifest's owners")
    try:
        if KAPITAN not in SpecifierSet(manifest["kapitan"]):
            findings.append(f"CMP-3: kapitan range {manifest['kapitan']} excludes {KAPITAN}")
    except InvalidSpecifier:
        findings.append(f"CMP-3: kapitan range {manifest['kapitan']!r} does not parse")
    allowed = {ln.split()[0] for ln in lines(os.path.join(a.policy, "binaries.txt"))} - {"kapitan-probe"}
    for b in manifest.get("binaries", []):
        if b.replace(" ", "-") not in allowed:
            findings.append(f"SEC-7: binary {b!r} is not on policy/binaries.txt")
    return findings + quality(os.path.dirname(a.manifest), manifest, entry, a.root_license, a.policy) \
        + security(entry, a.security_md, a.private_reporting, a.security_text)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["files", "entry", "manifest"])
    p.add_argument("--event", required=True)
    p.add_argument("--policy", required=True)
    p.add_argument("--files")
    p.add_argument("--path-file")
    p.add_argument("--head")
    p.add_argument("--base")
    p.add_argument("--reserved")
    p.add_argument("--entry")
    p.add_argument("--manifest")
    p.add_argument("--root-license")
    p.add_argument("--security-md")
    p.add_argument("--private-reporting")
    p.add_argument("--security-text")
    p.add_argument("--out")
    a = p.parse_args()
    findings = {"files": step_files, "entry": step_entry, "manifest": step_manifest}[a.step](a)
    if findings:
        print("\n".join(findings))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

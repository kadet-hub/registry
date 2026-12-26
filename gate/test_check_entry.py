import json
import os
import shutil
import tempfile
import unittest
from types import SimpleNamespace

import check_entry

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
POLICY = os.path.join(ROOT, "policy")
SHA = "a" * 40
OWNER, STRANGER, MAINTAINER = 1001, 2002, 3042152

ENTRY = """source:
  repo: https://github.com/example/demo.git
  path: generators/demo
  tag: {tag}
  sha: {sha}
owners: [{owners}]
"""
RECIPE = """source:
  repo: https://github.com/kadet-hub/recipes.git
  path: {name}
  tag: {name}-v{version}
  sha: {sha}
owners: [{owners}]
exceptions: []
"""
MANIFEST = """name: {name}
description: Demo generator
license: Apache-2.0
owners: [{owners}]
kapitan: "{kapitan}"
binaries: [{binaries}]
fixtures: tests/consumer
"""
APACHE = """
                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/
"""
TREE = {
    "README.md": "# demo\n\n```yaml\nparameters:\n  kapitan:\n    dependencies: []\n```\n",
    "CHANGELOG.md": "# Changelog\n\n## [1.0.0] - 2026-10-09\n\n- First release.\n",
    "LICENSE": APACHE,
}


class Case:
    def __init__(self, author=OWNER, base_entries=None, same_repo=False, author_id_bot=False, base_recipes=None):
        self.dir = tempfile.mkdtemp()
        self.base = os.path.join(self.dir, "base")
        os.makedirs(os.path.join(self.base, "generators"))
        shutil.copytree(POLICY, os.path.join(self.base, "policy"))
        for name, text in (base_entries or {}).items():
            self.write(f"base/generators/{name}.yaml", text)
        for name, text in (base_recipes or {}).items():
            self.write(f"base/recipes/{name}.yaml", text)
        head = {"full_name": "kadet-hub/registry" if same_repo else "someone/registry"}
        self.write("event.json", json.dumps({"pull_request": {
            "user": {"id": author}, "head": {"repo": head}, "base": {"repo": {"full_name": "kadet-hub/registry"}}}}))

    def p(self, rel):
        return os.path.join(self.dir, rel)

    def write(self, rel, text):
        os.makedirs(os.path.dirname(self.p(rel)) or self.dir, exist_ok=True)
        with open(self.p(rel), "w", encoding="utf-8") as f:
            f.write(text)

    def files(self, *files):
        self.write("files.jsonl", "".join(json.dumps(f) + "\n" for f in files))
        a = SimpleNamespace(event=self.p("event.json"), files=self.p("files.jsonl"), policy=POLICY, out=self.p("path"))
        findings = check_entry.step_files(a)
        with open(self.p("path"), encoding="utf-8") as f:
            return findings, f.read()

    def entry(self, path, text=None, reserved=None):
        self.write("path", path)
        if text is not None:
            self.write("head.yaml", text)
        if reserved is not None:
            self.write("reserved.txt", reserved)
        a = SimpleNamespace(event=self.p("event.json"), path_file=self.p("path"), head=self.p("head.yaml"),
                            base=self.base, reserved=self.p("reserved.txt"), policy=POLICY, out=self.p("entry.json"))
        return check_entry.step_entry(a)

    def manifest(self, text, files=None, root_license=None, security="SECURITY.md\n", reporting="true\n",
                 security_text="Mail security@example.org.\n"):
        for rel, content in {**TREE, **(files or {})}.items():
            if content is not None:
                self.write(f"gen/{rel}", content)
        self.write("gen/kapitan-generator.yaml", text)
        if root_license is not None:
            self.write("root-license", root_license)
        self.write("security-md", security)  # as gate/run writes them for REG-10
        self.write("private-reporting", reporting)
        self.write("security-text", security_text)
        a = SimpleNamespace(event=self.p("event.json"), entry=self.p("entry.json"),
                            manifest=self.p("gen/kapitan-generator.yaml"), policy=POLICY,
                            root_license=self.p("root-license"), security_md=self.p("security-md"),
                            private_reporting=self.p("private-reporting"), security_text=self.p("security-text"))
        return check_entry.step_manifest(a)


def entry(tag="v1.0.0", owners=OWNER, sha=SHA):
    return ENTRY.format(tag=tag, sha=sha, owners=owners)


def recipe(name="cert-manager", version="1.0.0", owners=OWNER, sha=SHA):
    return RECIPE.format(name=name, version=version, sha=sha, owners=owners)


def manifest(name="demo", owners=OWNER, kapitan=">=0.36.3,<0.37", binaries="", description="Demo generator"):
    return MANIFEST.format(name=name, owners=owners, kapitan=kapitan, binaries=binaries).replace("description: Demo generator", f"description: {description}")


def has(findings, prefix):
    return any(f.startswith(prefix) for f in findings)


class Files(unittest.TestCase):
    def test_single_entry(self):
        self.assertEqual(Case().files({"filename": "generators/demo.yaml", "status": "added"}), ([], "generators/demo.yaml"))

    def test_non_maintainer_extra_file_fails(self):
        f, _ = Case().files({"filename": "generators/demo.yaml", "status": "added"}, {"filename": "policy/imports.txt", "status": "modified"})
        self.assertTrue(has(f, "GI-2"))

    def test_non_maintainer_policy_only_fails(self):
        f, _ = Case().files({"filename": ".github/workflows/gate.yml", "status": "modified"})
        self.assertTrue(has(f, "GI-2"))

    def test_renovate_pin_update_passes(self):
        pins = [{"filename": f, "status": "modified"} for f in
                ("sandbox/Dockerfile", "scan/requirements.in", "scan/requirements.txt", ".github/workflows/gate.yml",
                 ".github/actions/setup-oras/action.yml", "sandbox/krab/requirements.txt", "sandbox/gitlab-ci.yml",
                 ".clusterfuzzlite/Dockerfile", ".clusterfuzzlite/requirements.txt", "sandbox/gopclntab/check", "demo/image.env",
                 "demo/src/kadet_try/__init__.py", "catalog/playground/package.json", "catalog/playground/package-lock.json")]
        bot = Case(author=check_entry.RENOVATE_BOT, same_repo=True)
        self.assertEqual(bot.files(*pins), ([], ""))
        for extra in ({"filename": "policy/imports.txt", "status": "modified"}, {"filename": "renovate.json", "status": "modified"},
                      {"filename": "gate/run", "status": "modified"}, {"filename": "catalog/playground/check", "status": "modified"}, {"filename": ".github/workflows/x.yml", "status": "added"},
                      {"filename": ".clusterfuzzlite/build.sh", "status": "modified"}, {"filename": "sandbox/gopclntab/classify.py", "status": "modified"},
                      {"filename": "sandbox/Dockerfile", "status": "removed"}):
            self.assertTrue(has(bot.files(*pins, extra)[0], "GI-2"), extra)
        self.assertTrue(has(Case(author=check_entry.RENOVATE_BOT).files(*pins)[0], "GI-2"))
        self.assertTrue(has(Case(same_repo=True).files(*pins)[0], "GI-2"))

    def test_non_maintainer_removal_fails(self):
        f, _ = Case().files({"filename": "generators/demo.yaml", "status": "removed"})
        self.assertTrue(has(f, "GI-2"))

    def test_maintainer_without_entry_passes(self):
        self.assertEqual(Case(author=MAINTAINER).files({"filename": "policy/imports.txt", "status": "modified"}), ([], ""))

    def test_bad_path_fails(self):
        f, _ = Case().files({"filename": "generators/$(id).yaml", "status": "added"})
        self.assertTrue(has(f, "REG-2"))

    def test_recipe_entry(self):  # REC-1: GI-2 as for a generator entry
        path = "recipes/cert-manager.yaml"
        self.assertEqual(Case().files({"filename": path, "status": "modified"}), ([], path))
        self.assertEqual(Case(author=MAINTAINER).files({"filename": path, "status": "removed"}), ([], "removed:" + path))
        # A removed path that names no entry is a finding, so step_entry never gets it.
        findings, out = Case(author=MAINTAINER).files({"filename": "generators/Demo.yaml", "status": "removed"})
        self.assertTrue(has(findings, "REG-2"))
        self.assertEqual(out, "")
        self.assertTrue(has(Case().files({"filename": path, "status": "added"}, {"filename": "policy/imports.txt", "status": "modified"})[0], "GI-2"))
        self.assertTrue(has(Case().files({"filename": path, "status": "removed"})[0], "GI-2"))
        self.assertTrue(has(Case(author=MAINTAINER).files({"filename": path, "status": "added"},
                                                          {"filename": "generators/demo.yaml", "status": "added"})[0], "GI-2: one entry"))
        self.assertTrue(has(Case().files({"filename": "recipes/cert-manager/x.yaml", "status": "added"})[0], "REG-2"))


class Entry(unittest.TestCase):
    def test_new_entry_passes(self):
        self.assertEqual(Case().entry("generators/demo.yaml", entry()), [])

    def test_schema_rejects_injection_and_bad_sha(self):
        self.assertTrue(has(Case().entry("generators/demo.yaml", entry(tag="v1.0.0-$(id)")), "QA-5"))
        self.assertTrue(has(Case().entry("generators/demo.yaml", entry(sha="main")), "QA-5"))
        self.assertTrue(has(Case().entry("generators/demo.yaml", entry().replace("example/demo.git", "example/demo")), "QA-5"))

    def test_not_utf8_is_a_finding(self):  # GI-14
        c = Case()
        c.write("head.yaml", "")
        with open(c.p("head.yaml"), "wb") as f:
            f.write(entry().encode() + b"# \xff\n")
        self.assertTrue(has(c.entry("generators/demo.yaml"), "GI-1: entry is not YAML"))

    def test_layout_order(self):
        text = entry().replace("  path: generators/demo\n", "").replace("  sha:", "  path: generators/demo\n  sha:")
        self.assertTrue(has(Case().entry("generators/demo.yaml", text), "REG-7"))

    def test_reserved_and_similar_names(self):
        self.assertTrue(has(Case().entry("generators/kapitan.yaml", entry()), "REG-2"))
        self.assertTrue(has(Case(base_entries={"kube-rnetes": entry()}).entry("generators/kubernetes.yaml", entry()), "REG-3"))

    def test_registry_packages_are_reserved(self):  # REG-2a
        for name in ("index", "sandbox", "mirror", "recipes"):
            with self.subTest(name=name):
                self.assertTrue(has(Case().entry(f"generators/{name}.yaml", entry()), f"REG-2: {name} is reserved"))

    def test_bump(self):
        c = Case(base_entries={"demo": entry()})
        self.assertEqual(c.entry("generators/demo.yaml", entry(tag="v1.1.0")), [])
        self.assertTrue(has(c.entry("generators/demo.yaml", entry(tag="v1.0.0", sha="b" * 40)), "REG-6"))
        yank = entry() + 'yanked:\n  "1.0.0": malicious\n'
        self.assertEqual(c.entry("generators/demo.yaml", yank), [])
        self.assertTrue(has(c.entry("generators/demo.yaml", entry(tag="other-v2.0.0")), "REG-6"))

    def test_bump_by_stranger_and_repo_change(self):
        self.assertTrue(has(Case(author=STRANGER, base_entries={"demo": entry()}).entry("generators/demo.yaml", entry(tag="v1.1.0")), "REG-5"))
        moved = entry(tag="v1.1.0").replace("example/demo.git", "attacker/demo.git")
        self.assertTrue(has(Case(base_entries={"demo": entry()}).entry("generators/demo.yaml", moved), "REG-8"))
        self.assertEqual(Case(author=MAINTAINER, base_entries={"demo": entry()}).entry("generators/demo.yaml", moved), [])

    def test_advisories_only_from_a_maintainer(self):
        adv = entry() + 'yanked:\n  "1.0.0": malicious\nadvisories:\n  "1.0.0": [GHSA-2345-6789-cfgh]\n'
        self.assertTrue(has(Case(base_entries={"demo": entry()}).entry("generators/demo.yaml", adv), "INC-1"))
        self.assertEqual(Case(author=MAINTAINER, base_entries={"demo": entry()}).entry("generators/demo.yaml", adv), [])
        self.assertTrue(has(Case(author=MAINTAINER, base_entries={"demo": entry()}).entry(
            "generators/demo.yaml", adv.replace("GHSA-2345-6789-cfgh", "CVE-2026-1")), "QA-5"))

    def test_only_a_maintainer_lifts_a_yank(self):  # INC-1a
        yank = 'yanked:\n  "1.0.0": malicious\n'
        base = {"demo": entry(tag="v1.1.0") + yank}
        for label, extra, ok in (("removed", "", False), ("reworded", yank.replace("malicious", "typo"), False),
                                 ("added", yank + '  "1.1.0": broken\n', True)):
            for author, allowed in ((MAINTAINER, True), (OWNER, ok)):
                with self.subTest(change=label, author=author):
                    out = Case(author=author, base_entries=base).entry("generators/demo.yaml", entry(tag="v1.1.0") + extra)
                    self.assertEqual(has(out, "INC-1a"), not allowed, out)

    def test_renovate_bump_needs_same_repo_branch(self):
        bump = entry(tag="v1.1.0")
        self.assertEqual(Case(author=check_entry.RENOVATE_BOT, same_repo=True, base_entries={"demo": entry()}).entry("generators/demo.yaml", bump), [])
        self.assertTrue(has(Case(author=check_entry.RENOVATE_BOT, base_entries={"demo": entry()}).entry("generators/demo.yaml", bump), "REG-5"))

    def test_removal_reserves_name(self):
        c = Case(author=MAINTAINER, base_entries={"demo": entry()})
        self.assertTrue(has(c.entry("removed:generators/demo.yaml", reserved="kapitan\n"), "REG-9"))
        self.assertEqual(c.entry("removed:generators/demo.yaml", reserved="kapitan\ndemo\n"), [])


class Recipe(unittest.TestCase):
    path = "recipes/cert-manager.yaml"

    def test_new_entry_needs_a_maintainer(self):  # REC-3
        self.assertEqual(Case(author=MAINTAINER).entry(self.path, recipe()), [])
        self.assertTrue(has(Case().entry(self.path, recipe()), "REC-3"))
        self.assertTrue(has(Case(author=check_entry.RENOVATE_BOT, same_repo=True).entry(self.path, recipe()), "REC-3"))

    def test_source_and_exceptions(self):  # REC-1
        c = Case(author=MAINTAINER)
        exception = "exceptions:\n  - {rule: 'semgrep:x', path: x.py, sha256: " + "c" * 64 + "}"
        for bad in (recipe().replace("kadet-hub/recipes.git", "example/recipes.git"),
                    recipe().replace("path: cert-manager", "path: certmanager"),
                    recipe().replace("path: cert-manager", "path: ."),
                    recipe().replace("cert-manager-v1.0.0", "v1.0.0"),
                    recipe().replace("cert-manager-v1.0.0", "cert-manager-1.0.0"),
                    recipe().replace("cert-manager-v1.0.0", "certmanager-v1.0.0"),
                    recipe().replace("exceptions: []", exception),
                    recipe().replace("exceptions: []\n", "")):
            self.assertTrue(has(c.entry(self.path, bad), "REC-1"), bad)

    def test_names(self):  # REC-2
        self.assertEqual(Case(author=MAINTAINER, base_entries={"certmanager": entry()}).entry(self.path, recipe()), [])
        self.assertEqual(Case(base_recipes={"cert-manager": recipe()}).entry("generators/certmanager.yaml", entry()), [])
        self.assertTrue(has(Case(author=MAINTAINER, base_recipes={"certmanager": recipe("certmanager")}).entry(self.path, recipe()), "REG-3"))
        for name in ("recipes", "kapitan"):
            self.assertTrue(has(Case(author=MAINTAINER).entry(f"recipes/{name}.yaml", recipe(name)), "REG-2"), name)
        self.assertTrue(has(Case().entry("generators/recipes.yaml", entry()), "REG-2"))

    def test_removal_reserves_name(self):  # REC-2, REG-9
        c = Case(author=MAINTAINER, base_recipes={"cert-manager": recipe()})
        self.assertTrue(has(c.entry("removed:" + self.path, reserved="kapitan\n"), "REG-9"))
        self.assertEqual(c.entry("removed:" + self.path, reserved="kapitan\ncert-manager\n"), [])

    def test_changes_follow_reg5(self):  # REC-1, REC-3
        base = {"cert-manager": recipe()}
        bump = recipe(version="1.1.0")
        self.assertEqual(Case(base_recipes=base).entry(self.path, bump), [])
        self.assertEqual(Case(author=check_entry.RENOVATE_BOT, same_repo=True, base_recipes=base).entry(self.path, bump), [])
        self.assertTrue(has(Case(author=STRANGER, base_recipes=base).entry(self.path, bump), "REG-5"))
        self.assertTrue(has(Case(base_recipes=base).entry(self.path, recipe(version="0.9.0")), "REG-6"))
        self.assertTrue(has(Case(base_recipes=base).entry(self.path, bump.replace("kadet-hub/recipes.git", "attacker/recipes.git")), "REG-8"))


class Manifest(unittest.TestCase):
    def setUp(self):
        self.c = Case()
        self.assertEqual(self.c.entry("generators/demo.yaml", entry()), [])

    def test_valid(self):
        self.assertEqual(self.c.manifest(manifest(binaries='"helm template"')), [])

    def test_not_utf8_is_a_finding(self):  # GI-14
        self.c.manifest(manifest())
        with open(self.c.p("gen/kapitan-generator.yaml"), "ab") as f:
            f.write(b"# \xff\n")
        a = SimpleNamespace(event=self.c.p("event.json"), entry=self.c.p("entry.json"),
                            manifest=self.c.p("gen/kapitan-generator.yaml"), policy=POLICY, root_license=None)
        self.assertTrue(has(check_entry.step_manifest(a), "QA-5: manifest is not YAML"))

    def test_failures(self):
        self.assertTrue(has(self.c.manifest(manifest(name="other")), "REG-2"))
        self.assertTrue(has(self.c.manifest(manifest(owners=STRANGER)), "REG-4"))
        self.assertTrue(has(self.c.manifest(manifest(kapitan=">=0.37")), "CMP-3"))
        self.assertTrue(has(self.c.manifest(manifest(binaries='"curl get"')), "SEC-7"))
        self.assertTrue(has(self.c.manifest(manifest() + "dependencies: [requests]\n"), "QA-5"))
        self.assertTrue(has(self.c.manifest(manifest().replace("tests/consumer", "../outside")), "QA-5"))
        chart = "charts:\n  - {{repo: https://charts.example.org, name: '{}', version: 1.0.0, sha256: {}, output_path: c}}\n"
        self.assertEqual(self.c.manifest(manifest() + chart.format("demo", "a" * 64)), [])
        self.assertTrue(has(self.c.manifest(manifest() + chart.format("--untardir=/x", "a" * 64)), "QA-5"))

    def test_description_without_control_characters(self):  # QA-5a
        self.assertEqual(self.c.manifest(manifest(description='"Renders \u00e9t\u00e9 & <b>tags</b>"')), [])
        for bad in ("\\e[31m", "\\u202e", "\\t"):
            self.assertTrue(has(self.c.manifest(manifest(description=f'"x{bad}y"')), "QA-5"), bad)

    def test_tags_come_from_the_list(self):
        self.assertEqual(self.c.manifest(manifest() + "tags: [helm, kubernetes]\n"), [])
        self.assertTrue(has(self.c.manifest(manifest() + "tags: [crypto]\n"), "QA-5"))


class Quality(unittest.TestCase):
    def setUp(self):
        self.c = Case()
        self.assertEqual(self.c.entry("generators/demo.yaml", entry()), [])

    def test_readme_needs_an_inventory_example(self):
        self.assertTrue(has(self.c.manifest(manifest(), {"README.md": "# demo\n\nparameters: outside a fence\n"}), "QA-1"))
        self.assertTrue(has(self.c.manifest(manifest(), {"README.md": None}), "QA-1"))

    def test_changelog_needs_a_heading_for_the_version(self):
        for text in ("## 1.0.0\n", "### v1.0.0 (2026-10-09)\n"):
            self.assertEqual(self.c.manifest(manifest(), {"CHANGELOG.md": text}), [], text)
        for text in ("- fixed 1.0.0 bug\n", "## 1.0.0-rc1\n", "## 11.0.0\n", "## 1.0.01\n"):
            self.assertTrue(has(self.c.manifest(manifest(), {"CHANGELOG.md": text}), "QA-1"), text)

    def test_version_matches_the_tag(self):  # QA-1a
        for text in ('__version__ = "1.0.0"\n', 'x = __version__ = "1.0.0"\n', "import os\n", "def f():\n    __version__ = 1\n"):
            self.assertEqual(self.c.manifest(manifest(), {"__init__.py": text}), [], text)
        for text in ('__version__ = "0.9.0"\n', '__version__ = "1.0.0"\n__version__ = "1.0.1"\n', '__version__ = VERSION\n',
                     "__version__ = '1.0.0\n", "x = " + "+".join(["1"] * 100000) + "\n"):
            self.assertTrue(has(self.c.manifest(manifest(), {"__init__.py": text}), "QA-1a"), text[:40])
        found = self.c.manifest(manifest(), {"__init__.py": "__version__ = 1\n" * 3})
        self.assertEqual(sum("QA-1a" in f for f in found), 1)

    def test_license_from_the_repository_root(self):
        self.assertTrue(has(self.c.manifest(manifest(), {"LICENSE": None}), "QA-1"))
        c = Case()
        c.entry("generators/demo.yaml", entry())
        self.assertEqual(c.manifest(manifest(), {"LICENSE": None}, root_license=APACHE), [])

    def test_license_must_be_listed_and_match(self):
        mit = "MIT License\n\nPermission is hereby granted, free of charge, to any person obtaining a copy\nof this software"
        self.assertTrue(has(self.c.manifest(manifest(), {"LICENSE": mit}), "QA-2"))
        self.assertEqual(self.c.manifest(manifest().replace("Apache-2.0", "MIT"), {"LICENSE": mit}), [])
        self.assertTrue(has(self.c.manifest(manifest().replace("Apache-2.0", "WTFPL")), "QA-2"))

    def test_bsd_clauses_are_told_apart(self):
        two = "Redistribution and use in source and binary forms, with or without\nmodification, are permitted"
        three = two + " ... 3. Neither the name of the copyright holder nor"
        bsd = manifest().replace("Apache-2.0", "{}")
        self.assertEqual(self.c.manifest(bsd.format("BSD-2-Clause"), {"LICENSE": two}), [])
        self.assertEqual(self.c.manifest(bsd.format("BSD-3-Clause"), {"LICENSE": three}), [])
        self.assertTrue(has(self.c.manifest(bsd.format("BSD-2-Clause"), {"LICENSE": three}), "QA-2"))
        self.assertTrue(has(self.c.manifest(bsd.format("BSD-3-Clause"), {"LICENSE": two}), "QA-2"))


class Security(unittest.TestCase):  # REG-10
    def test_needs_security_md_and_private_reporting(self):
        c = Case()
        self.assertEqual(c.entry("generators/demo.yaml", entry()), [])
        self.assertEqual(c.manifest(manifest()), [])
        self.assertEqual(c.manifest(manifest(), security="example/.github/SECURITY.md\n"), [])
        self.assertTrue(has(c.manifest(manifest(), security=""), "REG-10: no SECURITY.md"))
        for reporting in ("false\n", ""):
            self.assertTrue(has(c.manifest(manifest(), reporting=reporting), "REG-10: private vulnerability reporting"), reporting)

    def test_gitlab_needs_a_private_contact(self):
        c = Case()
        self.assertEqual(c.entry("generators/demo.yaml", entry().replace("github.com", "gitlab.com")), [])
        for text in ("Write to security@example.org.\n", "Open a Confidential Issue.\n", "Create the issue as `confidential`.\n"):
            self.assertEqual(c.manifest(manifest(), reporting="", security_text=text), [], text)
        for text in ("", "Open an issue.\n", "Write to security at example dot org.\n", "@example.org\n"):
            self.assertTrue(has(c.manifest(manifest(), reporting="", security_text=text), "REG-10: SECURITY.md names no private contact"), text)
        self.assertEqual(c.manifest(manifest(), security="", reporting="", security_text=""),
                         ["REG-10: no SECURITY.md at the root, in .github/ or docs/ of the commit, or in the owner's .github repository"])
        github = Case()
        self.assertEqual(github.entry("generators/demo.yaml", entry()), [])
        self.assertEqual(github.manifest(manifest(), security_text=""), [])  # private reporting is the channel there

    def test_only_a_new_commit_is_checked(self):
        c = Case(base_entries={"demo": entry()})
        self.assertEqual(c.entry("generators/demo.yaml", entry(tag="v1.1.0", sha="b" * 40)), [])
        self.assertTrue(has(c.manifest(manifest(), security=""), "REG-10: no SECURITY.md"))
        self.assertTrue(has(c.manifest(manifest(), reporting="false\n"), "REG-10: private vulnerability reporting"))
        self.assertEqual(c.entry("generators/demo.yaml", entry() + 'yanked:\n  "1.0.0": broken\n'), [])
        self.assertEqual(c.manifest(manifest(), security="", reporting="false\n"), [])


if __name__ == "__main__":
    unittest.main()

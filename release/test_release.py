import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import ClassVar

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from images import images
from index import build, changelog, notes
from sbom import sbom
from tree import read_dir, read_tar, tree_id, write_tar

GIT_ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "PATH": os.environ["PATH"]}


def git_tree(path):
    for cmd in (["git", "init", "-q"], ["git", "add", "-A"]):
        subprocess.run(cmd, cwd=path, check=True, env=GIT_ENV)
    return subprocess.run(["git", "write-tree"], cwd=path, check=True, env=GIT_ENV,
                          capture_output=True, text=True).stdout.strip()


def make_tree(path, executable=False):
    files = {"kapitan-generator.yaml": "name: x\n", "lib/b.py": "b = 1\n", "lib-a.py": "a\n", "lib/sub/c.j2": "{{ x }}\n"}
    for rel, text in files.items():
        os.makedirs(os.path.dirname(os.path.join(path, rel)), exist_ok=True)
        with open(os.path.join(path, rel), "w") as f:
            f.write(text)
    if executable:
        os.chmod(os.path.join(path, "lib/b.py"), 0o755)


class Tree(unittest.TestCase):
    def test_tar_is_reproducible_and_matches_git(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src")
            make_tree(src)
            files = read_dir(src)
            write_tar(files, os.path.join(d, "a.tar"))
            write_tar(dict(reversed(list(files.items()))), os.path.join(d, "b.tar"))
            with open(os.path.join(d, "a.tar"), "rb") as a, open(os.path.join(d, "b.tar"), "rb") as b:
                self.assertEqual(a.read(), b.read())
            expected = git_tree(src)
            self.assertEqual(tree_id(files), expected)
            self.assertEqual(tree_id(read_tar(os.path.join(d, "a.tar"))), expected)

    def test_executable_source_fails_the_tree_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src")
            make_tree(src, executable=True)
            write_tar(read_dir(src), os.path.join(d, "a.tar"))
            self.assertNotEqual(tree_id(read_tar(os.path.join(d, "a.tar"))), git_tree(src))


NOW, LATER = "2026-10-09T00:00:00Z", "2026-10-10T00:00:00Z"


def version(name, v, digest="sha256:" + "a" * 64):
    return {"digest": digest, "meta": {"name": name, "version": v, "tree": "t", "license": "MIT"}}


class Index(unittest.TestCase):
    def test_yanked_and_removed(self):
        index = build([version("gen", "1.0.0"), version("gen", "1.1.0"), version("old", "0.1.0")],
                      {"gen": {"yanked": {"1.0.0": "broken"}}}, None, NOW)
        gens = index["generators"]
        self.assertEqual(index["serial"], 1)
        self.assertEqual(gens["gen"]["1.0.0"]["yanked"], "broken")
        self.assertIsNone(gens["gen"]["1.1.0"]["yanked"])
        self.assertEqual(gens["old"]["0.1.0"]["yanked"], "entry removed")
        self.assertEqual(gens["gen"]["1.1.0"]["digest"], "sha256:" + "a" * 64)
        self.assertEqual(gens["gen"]["1.1.0"]["advisories"], [])

    def test_serial_increases_only_on_change(self):
        entries = {"gen": {}}
        first = build([version("gen", "1.0.0")], entries, None, NOW)
        self.assertIsNone(build([version("gen", "1.0.0")], entries, first, LATER))
        second = build([version("gen", "1.0.0")], {"gen": {"yanked": {"1.0.0": "x"}}}, first, LATER)
        self.assertEqual(second["serial"], 2)

    def test_published_is_kept_from_the_previous_index(self):
        first = build([version("gen", "1.0.0")], {"gen": {}}, None, NOW)
        second = build([version("gen", "1.0.0"), version("gen", "1.1.0")], {"gen": {}}, first, LATER)
        self.assertEqual(second["generators"]["gen"]["1.0.0"]["published"], NOW)
        self.assertEqual(second["generators"]["gen"]["1.1.0"]["published"], LATER)

    def test_deleted_yanked_version_stays_with_its_advisory(self):
        entries = {"gen": {"yanked": {"1.0.0": "malicious"}, "advisories": {"1.0.0": ["GHSA-2345-6789-cfgh"]}}}
        first = build([version("gen", "1.0.0"), version("gen", "1.1.0")], entries, None, NOW)
        self.assertEqual(first["generators"]["gen"]["1.0.0"]["advisories"], ["GHSA-2345-6789-cfgh"])
        second = build([version("gen", "1.1.0")], entries, first, LATER)
        self.assertIsNone(second)
        kept = build([version("gen", "1.1.0")], {"gen": {"yanked": {"1.0.0": "malicious, see advisory"},
                                                         "advisories": entries["gen"]["advisories"]}}, first, LATER)
        record = kept["generators"]["gen"]["1.0.0"]
        self.assertEqual((record["digest"], record["yanked"], record["advisories"], record["published"]),
                         ("sha256:" + "a" * 64, "malicious, see advisory", ["GHSA-2345-6789-cfgh"], NOW))

    def test_missing_version_that_is_not_yanked_fails(self):  # PUB-4a
        first = build([version("gen", "1.0.0")], {"gen": {}}, None, NOW)
        with self.assertRaisesRegex(SystemExit, "PUB-4a: gen 1.0.0 is in the previous index"):
            build([], {"gen": {}}, first, LATER)

    def test_lifted_yank(self):  # INC-1a
        first = build([version("gen", "1.0.0")], {"gen": {"yanked": {"1.0.0": "broken"}}}, None, NOW)
        lifted = build([version("gen", "1.0.0")], {"gen": {}}, first, LATER)
        self.assertIsNone(lifted["generators"]["gen"]["1.0.0"]["yanked"])
        # Its artifact was deleted, so the yank must stay.
        with self.assertRaisesRegex(SystemExit, "PUB-4a: gen 1.0.0"):
            build([], {"gen": {}}, first, LATER)

    def test_release_notes(self):
        first = build([version("gen", "1.0.0")], {"gen": {}}, None, NOW)
        self.assertEqual(notes(None, first), "Index serial 1.\n\nAdded:\n\n- gen 1.0.0\n")
        second = build([version("gen", "1.0.0"), version("gen", "1.1.0")], {"gen": {"yanked": {"1.0.0": "broken"}}},
                       first, LATER)
        self.assertEqual(notes(first, second), "Index serial 2, changes since serial 1.\n\nAdded:\n\n- gen 1.1.0"
                                               "\n\nYanked:\n\n- gen 1.0.0: broken\n")
        third = build([version("gen", "1.0.0"), version("gen", "1.1.0")],
                      {"gen": {"yanked": {"1.0.0": "broken"}, "advisories": {"1.0.0": ["GHSA-2345-6789-cfgh"]}}},
                      second, LATER)
        self.assertEqual(notes(second, third), "Index serial 3, changes since serial 2.\n\nNo version added or yanked.\n")
        fourth = build([version("gen", "1.0.0"), version("gen", "1.1.0")], {"gen": {}}, third, LATER,
                       [version("gen", "2.0.0"), version("gen", "2.1.0")], {"gen": {"yanked": {"2.0.0": "broken"}}})
        self.assertEqual(notes(third, fourth), "Index serial 4, changes since serial 3.\n\nAdded:\n\n- recipe gen 2.0.0"
                                               "\n- recipe gen 2.1.0\n\nYanked:\n\n- recipe gen 2.0.0: broken\n")

    def test_release_notes_with_changelog(self):  # CON-10
        old = "# Changelog\n\nIntro.\n\n## 2026-11-05: a (#1)\n\nA.\n"
        new = ("# Changelog\n\nIntro.\n\n## 2026-11-07: c (#3)\n\nC.\n\n### Detail\n\nD.\n\n"
               "## 2026-11-06: b (#2)\n\nB.\n\n## 2026-11-05: a (#1)\n\nA, reworded.\n")
        self.assertEqual(changelog(old, new), ["## 2026-11-07: c (#3)\n\nC.\n\n### Detail\n\nD.", "## 2026-11-06: b (#2)\n\nB."])
        self.assertEqual(changelog(new, new), [])
        self.assertEqual(changelog("", "# Changelog\n\nIntro only.\n"), [])
        first = build([version("gen", "1.0.0")], {"gen": {}}, None, NOW)
        self.assertEqual(notes(None, first, changelog(old, new)),
                         "Index serial 1.\n\nAdded:\n\n- gen 1.0.0\n\nConsumer workflow changes (CHANGELOG.md):\n\n"
                         "## 2026-11-07: c (#3)\n\nC.\n\n### Detail\n\nD.\n\n## 2026-11-06: b (#2)\n\nB.\n")

    def test_recipes(self):  # REC-13
        gens, entries = [version("gen", "1.0.0"), version("old", "0.1.0")], {"gen": {"yanked": {"1.0.0": "broken"}}}
        first = build(gens, entries, None, NOW)
        self.assertEqual(first["recipes"], {})
        # An index from before REC-13, without the key, equals one without recipes.
        before = {k: v for k, v in first.items() if k != "recipes"}
        self.assertIsNone(build(gens, entries, before, LATER))
        # Recipes in a section of their own: a recipe of a generator's name has its own entry, yank and records.
        recipes = [version("gen", "1.0.0", "sha256:" + "c" * 64), version("gen", "1.1.0"), version("gone", "1.0.0")]
        second = build(gens, entries, before, LATER, recipes, {"gen": {"yanked": {"1.1.0": "pins a broken generator"},
                                                                       "advisories": {"1.1.0": ["GHSA-2345-6789-cfgh"]}}})
        self.assertEqual(second["serial"], 2)
        self.assertEqual(json.dumps(second["generators"], sort_keys=True, indent=1), json.dumps(first["generators"], sort_keys=True, indent=1))
        self.assertEqual(second["recipes"]["gen"]["1.0.0"], {"tree": "t", "license": "MIT", "digest": "sha256:" + "c" * 64,
                                                             "yanked": None, "advisories": [], "published": LATER})
        self.assertEqual((second["recipes"]["gen"]["1.1.0"]["yanked"], second["recipes"]["gen"]["1.1.0"]["advisories"]),
                         ("pins a broken generator", ["GHSA-2345-6789-cfgh"]))
        self.assertEqual(second["recipes"]["gone"]["1.0.0"]["yanked"], "entry removed")
        # published is kept, and a deleted yanked recipe version stays listed, as does a removed recipe's (INC-1).
        third = build(gens, entries, second, "2026-10-11T00:00:00Z", recipes[:1], {"gen": {"yanked": {"1.1.0": "deleted"}}})
        self.assertEqual(third["recipes"]["gen"]["1.0.0"]["published"], LATER)
        self.assertEqual(third["recipes"]["gen"]["1.1.0"]["yanked"], "deleted")
        self.assertEqual(third["recipes"]["gone"]["1.0.0"]["yanked"], "entry removed")


if __name__ == "__main__":
    unittest.main()


class Sbom(unittest.TestCase):
    def test_document_lists_every_file_with_checksums(self):
        meta = {"name": "demo", "version": "1.2.0", "license": "Apache-2.0", "description": "Demo",
                "source": {"repo": "https://github.com/example/demo.git", "path": "gen", "sha": "c" * 40}}
        with tempfile.TemporaryDirectory() as tmp:
            make_tree(os.path.join(tmp, "src"))
            tar = os.path.join(tmp, "demo.tar")
            write_tar(read_dir(os.path.join(tmp, "src")), tar)
            doc = sbom(tar, meta, "ghcr.io/kadet-hub/demo", "sha256:" + "a" * 64, "2026-10-11T00:00:00Z")
        self.assertEqual((doc["spdxVersion"], doc["SPDXID"], doc["dataLicense"]), ("SPDX-2.3", "SPDXRef-DOCUMENT", "CC0-1.0"))
        pkg = doc["packages"][0]
        self.assertEqual((pkg["name"], pkg["versionInfo"], pkg["licenseDeclared"]), ("demo", "1.2.0", "Apache-2.0"))
        self.assertEqual(pkg["downloadLocation"], f"git+https://github.com/example/demo.git@{'c' * 40}#gen")
        self.assertEqual(pkg["externalRefs"][0]["referenceLocator"],
                         f"pkg:oci/demo@sha256%3A{'a' * 64}?repository_url=ghcr.io/kadet-hub/demo&tag=1.2.0")
        names = sorted(f["fileName"] for f in doc["files"])
        self.assertEqual(names, ["./kapitan-generator.yaml", "./lib-a.py", "./lib/b.py", "./lib/sub/c.j2"])
        b = next(f for f in doc["files"] if f["fileName"] == "./lib/b.py")
        self.assertIn({"algorithm": "SHA256", "checksumValue": hashlib.sha256(b"b = 1\n").hexdigest()}, b["checksums"])
        sha1s = sorted(c["checksumValue"] for f in doc["files"] for c in f["checksums"] if c["algorithm"] == "SHA1")
        self.assertEqual(pkg["packageVerificationCode"]["packageVerificationCodeValue"], hashlib.sha1("".join(sha1s).encode()).hexdigest())
        self.assertEqual(len({f["SPDXID"] for f in doc["files"]}), 4)
        self.assertEqual(len(doc["relationships"]), 5)
        json.dumps(doc)

    def test_schema_groups(self):  # PUB-8
        meta = {"name": "demo", "version": "1.2.0", "license": "Apache-2.0", "description": "Demo",
                "source": {"repo": "https://github.com/example/demo.git", "path": "gen", "sha": "c" * 40}}
        files = ["kapitan-generator.yaml", "schemas/sources.yaml", "schemas/core/secret_v1.json", "schemas/core/NOTICE",
                 "schemas/core/hostnameconfig_v1alpha1.json", "schemas/kyverno.io/policy_v1.json", "schemas/kyverno.io/crds/policies.yaml",
                 "schemas/terraform/hashicorp_aws_6.69.1.json", "schemas/example.org/thing_v1.json", "schemasx/core/a_v1.json"]
        sources = {
            "core": {"software": "Kubernetes", "version": "1.37.1", "license": "Apache-2.0",
                     "source": "https://github.com/yannh/kubernetes-json-schema/tree/abc/v1.37.1-standalone-strict"},
            "core/v1alpha1": {"software": "Talos", "version": "1.14.3", "license": "MPL-2.0", "copyright": "Sidero Labs",
                              "source": "https://github.com/siderolabs/talos/blob/v1.14.3/config.schema.json"},
            "kyverno.io": {"software": "Kyverno", "version": "1.19.1", "license": "Apache-2.0",
                           "source": "https://example.org/a https://example.org/b", "copyright": ["Copyright 2020 A", "Copyright 2021 B"]},
            "terraform/hashicorp/aws": {"software": "hashicorp/aws", "version": "6.69.1",
                                        "source": "https://registry.terraform.io/providers/hashicorp/aws/6.69.1"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            tar = os.path.join(tmp, "demo.tar")
            write_tar({f: (False, f.encode()) for f in files}, tar)
            doc = sbom(tar, meta, "ghcr.io/kadet-hub/demo", "sha256:" + "a" * 64, NOW, {"dir": "schemas", "sources": sources})
        ids = {f["SPDXID"]: f["fileName"][2:] for f in doc["files"]}
        self.assertEqual(sorted(ids.values()), sorted(files))  # every file stays listed (CAT-29)
        pkgs = {p["SPDXID"]: p for p in doc["packages"]}
        generator = pkgs.pop("SPDXRef-Package")
        self.assertEqual(sorted(ids[i] for i in generator["hasFiles"]),
                         ["kapitan-generator.yaml", "schemas/sources.yaml", "schemasx/core/a_v1.json"])
        groups = {p["summary"]: (p, sorted(ids[i] for i in p["hasFiles"])) for p in pkgs.values()}
        self.assertEqual({k: v[1] for k, v in groups.items()}, {
            "Schemas of the sources.yaml entry core": ["schemas/core/NOTICE", "schemas/core/secret_v1.json"],
            "Schemas of the sources.yaml entry core/v1alpha1": ["schemas/core/hostnameconfig_v1alpha1.json"],
            "Schemas of the sources.yaml entry kyverno.io": ["schemas/kyverno.io/crds/policies.yaml", "schemas/kyverno.io/policy_v1.json"],
            "Schemas of the sources.yaml entry terraform/hashicorp/aws": ["schemas/terraform/hashicorp_aws_6.69.1.json"],
            "Schemas of example.org without a sources.yaml entry": ["schemas/example.org/thing_v1.json"]})
        fields = ("name", "versionInfo", "downloadLocation", "licenseDeclared", "copyrightText", "sourceInfo")
        got = {k: tuple(v[0].get(f) for f in fields) for k, v in groups.items()}
        self.assertEqual(got["Schemas of the sources.yaml entry core/v1alpha1"],
                         ("Talos", "1.14.3", sources["core/v1alpha1"]["source"], "MPL-2.0", "Sidero Labs", None))
        # Two URLs are no download location; the copyright list is one line per holder.
        self.assertEqual(got["Schemas of the sources.yaml entry kyverno.io"],
                         ("Kyverno", "1.19.1", "NOASSERTION", "Apache-2.0", "Copyright 2020 A\nCopyright 2021 B", sources["kyverno.io"]["source"]))
        self.assertEqual(got["Schemas of the sources.yaml entry terraform/hashicorp/aws"][3:5], ("NOASSERTION", "NOASSERTION"))
        self.assertEqual(got["Schemas of example.org without a sources.yaml entry"],
                         ("example.org", None, "NOASSERTION", "NOASSERTION", "NOASSERTION", None))
        rel = {(r["spdxElementId"], r["relationshipType"], r["relatedSpdxElement"]) for r in doc["relationships"]}
        for p in pkgs.values():
            self.assertIn(("SPDXRef-Package", "CONTAINS", p["SPDXID"]), rel)
            self.assertTrue({("SPDXRef-Package", "CONTAINS", i) for i in p["hasFiles"]}.isdisjoint(rel))
            self.assertTrue({(p["SPDXID"], "CONTAINS", i) for i in p["hasFiles"]} <= rel)
            sha1s = sorted(c["checksumValue"] for f in doc["files"] if f["SPDXID"] in p["hasFiles"] for c in f["checksums"] if c["algorithm"] == "SHA1")
            self.assertEqual(p["packageVerificationCode"]["packageVerificationCodeValue"], hashlib.sha1("".join(sha1s).encode()).hexdigest())
        # Without sources.yaml every group is NOASSERTION, named after its directory.
        with tempfile.TemporaryDirectory() as tmp:
            tar = os.path.join(tmp, "demo.tar")
            write_tar({f: (False, f.encode()) for f in files}, tar)
            doc = sbom(tar, meta, "ghcr.io/kadet-hub/demo", "sha256:" + "a" * 64, NOW, {"dir": "schemas", "sources": {}})
        self.assertEqual(sorted((p["name"], p["licenseDeclared"]) for p in doc["packages"][1:]),
                         [(g, "NOASSERTION") for g in ("core", "example.org", "kyverno.io", "terraform")])

    def test_recipe_dependencies(self):  # REC-12
        digest = "sha256:" + "b" * 64
        meta = {"name": "demo", "version": "1.0.0", "license": "Apache-2.0", "description": "Demo",
                "source": {"repo": "https://github.com/kadet-hub/recipes.git", "path": "demo", "sha": "c" * 40},
                "generators": [{"name": "kubernetes", "version": "1.9.0", "digest": digest}],
                "images": [f"quay.io/jetstack/cert-manager-controller:v1.21.2@{digest}", "nginx:1.25"]}
        with tempfile.TemporaryDirectory() as tmp:
            tar = os.path.join(tmp, "demo.tar")
            write_tar({"init.yml": (False, b"{}\n")}, tar)
            doc = sbom(tar, meta, "ghcr.io/kadet-hub/recipes/demo", "sha256:" + "a" * 64, NOW)
        deps = {p["name"]: (p.get("versionInfo"), p.get("primaryPackagePurpose"), p["externalRefs"][0]["referenceLocator"])
                for p in doc["packages"][1:]}
        self.assertEqual(deps, {
            "kubernetes": ("1.9.0", None, f"pkg:oci/kubernetes@sha256%3A{'b' * 64}?repository_url=ghcr.io/kadet-hub/kubernetes&tag=1.9.0"),
            "quay.io/jetstack/cert-manager-controller": ("v1.21.2", "CONTAINER", (f"pkg:oci/cert-manager-controller@sha256%3A{'b' * 64}"
                                                          "?repository_url=quay.io/jetstack/cert-manager-controller&tag=v1.21.2")),
            # Without a digest pkg:oci does not apply.
            "docker.io/library/nginx": ("1.25", "CONTAINER", "pkg:docker/library/nginx@1.25?repository_url=docker.io")})
        depends = [r["relatedSpdxElement"] for r in doc["relationships"] if r["relationshipType"] == "DEPENDS_ON" and r["spdxElementId"] == "SPDXRef-Package"]
        self.assertEqual(sorted(depends), sorted(p["SPDXID"] for p in doc["packages"][1:]))
        self.assertEqual(len({p["SPDXID"] for p in doc["packages"]}), 4)


class Images(unittest.TestCase):
    """REC-12: release/images.py lists the container images of rendered objects."""

    def test_pod_lists_at_any_depth(self):
        pod = {"containers": [{"name": "a", "image": "a:1"}, {"name": "b", "image": "b:1"}],
               "initContainers": [{"image": "init:1"}], "ephemeralContainers": [{"image": "debug:1"}]}
        docs = [
            {"apiVersion": "v1", "kind": "Pod", "spec": pod},
            {"apiVersion": "apps/v1", "kind": "Deployment", "spec": {"template": {"spec": {"containers": [{"image": "a:1"}]}}}},
            {"apiVersion": "batch/v1", "kind": "CronJob",
             "spec": {"jobTemplate": {"spec": {"template": {"spec": {"containers": [{"image": "cron:1"}]}}}}}},
            # A custom resource that embeds a pod template; an image named elsewhere is not one of these fields.
            {"apiVersion": "example.org/v1", "kind": "Thing", "spec": {"imageName": "x:1", "podTemplate": {"spec": {"containers": [
                {"image": "cr:1", "env": [{"name": "RELATED_IMAGE_X", "value": "related:1"}]}]}}}},
            {"apiVersion": "v1", "kind": "List", "items": [{"spec": {"containers": [{"image": 3}, "c", {"name": "no-image"}]}}]},
            {"apiVersion": "v1", "kind": "ConfigMap", "data": {"containers": "image: y:1"}},
        ]
        self.assertEqual(images(docs), ["a:1", "b:1", "cr:1", "cron:1", "debug:1", "init:1"])
        self.assertEqual(images([]), [])


ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REPO = "https://github.com/example/demo.git"
# Fakes for release/output-diff and release/sign: the registry, git, and the
# fetch and compile steps the gate's own tests cover.
FAKES = {
    "bin/oras": """#!/usr/bin/env bash
case "$1 $2" in
  "manifest fetch") [[ -n ${FAKE_INDEX:-} ]] || { echo "$4: not found" >&2; exit 1; }; echo '{"layers": [{"digest": "sha256:1"}]}' ;;
  "blob fetch") cp -- "$FAKE_INDEX" "$4" ;;
  "blob push") ;;
  "manifest push") [[ -z ${FAKE_PUSHED:-} ]] || cp -- "${@: -1}" "$FAKE_PUSHED" ;;
  "resolve --") [[ " ${FAKE_TAGGED:-} " == *" $3 "* ]] || { echo "$3: not found" >&2; exit 1; }; echo sha256:tagged ;;
  *) echo "$*: not found" >&2; exit 1 ;;
esac
""",
    "bin/git": "#!/usr/bin/env bash\nfor a; do if [[ $a == rev-parse ]]; then echo \"$FAKE_TREE\"; elif [[ $a == ls-tree ]]; then printf '100644 blob x\\tLICENSE\\n'; fi; done\n",
    "root/gate/fetch_tree.py": """import os, sys
a = dict(zip(sys.argv[1::2], sys.argv[2::2]))
if a["--rev"] == "unreachable":
    sys.exit(1)
os.makedirs(a["--out"])
with open(os.path.join(a["--out"], "rev"), "w") as f:
    f.write(a["--rev"])
""",
    "root/gate/fetch-charts": "#!/usr/bin/env bash\nmkdir -p -- \"$2\"\n",
    "root/sandbox/gate-compile": """#!/usr/bin/env bash
rev=$(cat -- "$1/rev")
[[ $COMPILE_ONLY == 1 && $rev != broken ]] || exit 1
mkdir -p -- "$OUTPUT_DIR/compiled/t"
printf 'rev: %s\\nport: 80\\n' "$rev" >"$OUTPUT_DIR/compiled/t/svc.yml"
""",
    "root/generators/demo.yaml": f"source:\n  repo: {REPO}\n  path: .\n  tag: v1.13.0\n  sha: {'c' * 40}\nyanked:\n  1.12.0: broken\n",
    # A recipe of the generator's name (DEC-19). Its checks compile the rev; broken writes no output, failing fails after it.
    "root/recipes/demo.yaml": f"source:\n  repo: {REPO}\n  path: demo\n  tag: demo-v1.0.0\n  sha: {'d' * 40}\nyanked:\n  0.3.0: broken\n",
    "root/gate/recipe-checks": """#!/usr/bin/env bash
echo "recipe-checks $2 GH_TOKEN=${GH_TOKEN:-unset}" >>"${FAKE_LOG:-/dev/null}"
mkdir -- "$4" "$4/static" "$4/proof"
[[ $2 != broken ]] || exit 1
mkdir -p -- "$4/proof/out/compiled/$3"
printf 'rev: %s\\nport: 80\\n' "$2" >"$4/proof/out/compiled/$3/svc.yml"
if [[ -n ${FAKE_RECIPE_JSON:-} ]]; then cp -- "$FAKE_RECIPE_JSON" "$4/static/recipe.json"; fi
printf '%s' "${FAKE_SEC12:-}"
[[ $2 != failing ]]
""",
}


def listed(sha, yanked=None):
    return {"yanked": yanked, "source": {"repo": REPO, "path": ".", "tag": "v", "sha": sha}}


class OutputDiff(unittest.TestCase):
    """PUB-9: release/output-diff and release/sign with fake tools."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.root = os.path.join(self.tmp, "root")
        shutil.copytree(os.path.join(ROOT, "release"), os.path.join(self.root, "release"))
        os.makedirs(os.path.join(self.root, "gate"))
        shutil.copy(os.path.join(ROOT, "gate", "output_diff.py"), os.path.join(self.root, "gate"))
        for rel, text in FAKES.items():
            path = os.path.join(self.tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(path, 0o755)
        self.env = dict(os.environ, PATH=os.path.join(self.tmp, "bin") + os.pathsep + os.environ["PATH"],
                        REGISTRY="ghcr.io/kadet-hub", IDENTITY="x", GITHUB_REPOSITORY="kadet-hub/registry", GH_TOKEN="x")

    def output_diff(self, versions):
        run = tempfile.mkdtemp(dir=self.tmp)
        env = dict(self.env)
        if versions is not None:
            env["FAKE_INDEX"] = os.path.join(run, "index.json")
            with open(env["FAKE_INDEX"], "w", encoding="utf-8") as f:
                json.dump({"serial": 1, "generators": {"demo": versions}}, f)
        os.makedirs(os.path.join(run, "new", "compiled", "t"))
        with open(os.path.join(run, "new", "compiled", "t", "svc.yml"), "w", encoding="utf-8") as f:
            f.write("port: 8080\n")
        open(os.path.join(run, "compile.txt"), "w").close()
        p = subprocess.run([os.path.join(self.root, "release", "output-diff"), "demo", os.path.join(run, "new"),
                            os.path.join(run, "compile.txt"), run], env=env, capture_output=True, text=True, check=True)
        diff = os.path.join(run, "output.diff")
        if not os.path.exists(diff):
            return json.loads(p.stdout), None
        with open(diff, "rb") as f:
            return json.loads(p.stdout), f.read()

    def test_diff_against_the_newest_listed_version(self):
        # 1.12.0 is yanked on main, 1.11.0 in the index; 1.10.0 sorts above 1.9.0.
        record, diff = self.output_diff({"1.9.0": listed("s9"), "1.10.0": listed("s10"),
                                         "1.11.0": listed("s11", "broken"), "1.12.0": listed("s12")})
        self.assertEqual(record, {"base": "1.10.0", "files": 1, "hunks": 1, "sha256": hashlib.sha256(diff).hexdigest()})
        self.assertIn(b"-rev: s10\n-port: 80\n+port: 8080\n", diff)

    def test_missing_base_and_failures_are_recorded(self):
        none = {"base": None, "error": "no earlier listed version"}
        self.assertEqual(self.output_diff(None), (none, None))  # no index yet
        self.assertEqual(self.output_diff({"1.0.0": listed("s1", "broken")}), (none, None))
        self.assertEqual(self.output_diff({"1.0.0": listed("unreachable")}), ({"base": "1.0.0", "error": "base not fetched"}, None))
        self.assertEqual(self.output_diff({"1.0.0": listed("broken")}), ({"base": "1.0.0", "error": "base did not compile"}, None))

    def test_recipe_base(self):  # PUB-9 for a recipe (REC-12)
        def run(recipes):
            out = tempfile.mkdtemp(dir=self.tmp)
            index = os.path.join(out, "index.json")
            with open(index, "w", encoding="utf-8") as f:
                json.dump({"serial": 1, "generators": {"demo": {"9.0.0": listed("gen")}}, "recipes": {"demo": recipes}}, f)
            os.makedirs(os.path.join(out, "new", "compiled", "demo"))
            with open(os.path.join(out, "new", "compiled", "demo", "svc.yml"), "w", encoding="utf-8") as f:
                f.write("port: 8080\n")
            open(os.path.join(out, "compile.txt"), "w").close()
            p = subprocess.run([os.path.join(self.root, "release", "output-diff"), "recipes/demo", os.path.join(out, "new"),
                                os.path.join(out, "compile.txt"), out], env=dict(self.env, FAKE_INDEX=index),
                               capture_output=True, text=True, check=True)
            if not os.path.exists(os.path.join(out, "output.diff")):
                return json.loads(p.stdout), None
            with open(os.path.join(out, "output.diff"), "rb") as f:
                return json.loads(p.stdout), f.read()
        # The newest listed recipe version that neither the index nor the entry yanks, not the generator's.
        record, diff = run({"0.1.0": listed("r1"), "0.2.0": listed("r2"), "0.3.0": listed("r3"), "0.4.0": listed("r4", "broken")})
        self.assertEqual(record, {"base": "0.2.0", "files": 1, "hunks": 1, "sha256": hashlib.sha256(diff).hexdigest()})
        self.assertIn(b"-rev: r2\n-port: 80\n+port: 8080\n", diff)
        # A base whose checks fail after its compile is compared (REC-10); one without output is not.
        self.assertEqual(run({"0.1.0": listed("failing")})[0]["base"], "0.1.0")
        self.assertEqual(run({"0.1.0": listed("failing")})[0].get("error"), None)
        self.assertEqual(run({"0.1.0": listed("broken")}), ({"base": "0.1.0", "error": "base did not compile"}, None))
        self.assertEqual(run({}), ({"base": None, "error": "no earlier listed version"}, None))

    def sign(self, record, diff):
        built = os.path.join(self.tmp, "built")
        shutil.rmtree(built, ignore_errors=True)
        make_tree(os.path.join(built, "src"))
        files = read_dir(os.path.join(built, "src"))
        write_tar(files, os.path.join(built, "demo.tar"))
        meta = {"name": "demo", "version": "1.13.0", "tree": tree_id(files), "license": "MIT", "description": "Demo",
                "source": {"repo": REPO, "path": ".", "tag": "v1.13.0", "sha": "c" * 40}, "output_diff": record}
        with open(os.path.join(built, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        if diff is not None:
            with open(os.path.join(built, "output.diff"), "w", encoding="utf-8") as f:
                f.write(diff)
        outputs = os.path.join(self.tmp, "outputs")
        open(outputs, "w").close()
        subprocess.run([os.path.join(self.root, "release", "sign"), "demo", built], check=True, capture_output=True,
                       env=dict(self.env, FAKE_TREE=tree_id(files), GITHUB_OUTPUT=outputs))
        with open(outputs, encoding="utf-8") as f:
            return dict(line.rstrip("\n").split("=", 1) for line in f)

    def test_sign_attests_the_diff_with_its_record(self):
        record = {"base": "1.10.0", "files": 1, "hunks": 1, "sha256": "a" * 64}
        outputs = self.sign(record, "-port: 80\n+port: 8080\n<script>\n")
        self.assertEqual(outputs["publish"], "true")
        with open(outputs["diff"], encoding="utf-8") as f:
            self.assertEqual(json.load(f), dict(record, diff="-port: 80\n+port: 8080\n<script>\n"))
        outputs = self.sign({"base": None, "error": "no earlier listed version"}, None)
        self.assertEqual(outputs["publish"], "true")
        self.assertNotIn("diff", outputs)
        with open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8") as f:
            workflow = f.read()
        start = workflow.index("- name: Attest the output diff")
        step = workflow[start:workflow.index("- name: Tag", start)]
        for line in ("if: steps.push.outputs.publish == 'true' && steps.push.outputs.diff != ''",
                     "subject-digest: ${{ steps.push.outputs.digest }}",
                     "predicate-type: https://kadet-hub.org/output-diff/v1",
                     "predicate-path: ${{ steps.push.outputs.diff }}"):
            self.assertIn(line, step)

    def test_oci_attestations_are_pushed_to_the_registry(self):  # PUB-3a
        with open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8") as f:
            steps = f.read().split("uses: actions/attest@")[1:]
        oci = [s.split("\n      - ", 1)[0] for s in steps if "subject-digest:" in s.split("\n      - ", 1)[0]]
        self.assertEqual(len(oci), 6)  # artifact provenance, SBOM, output diff, sandbox image and its SBOM, index manifest
        for step in oci:
            self.assertIn("push-to-registry: true", step)
            self.assertIn("create-storage-record: false", step)


# Fakes for release/build-all on top of FAKES: build.py in the sandbox image,
# the static checks, and a compile gate that passed.
BUILD_FAKES = {
    "bin/docker": """#!/usr/bin/env bash
for a; do [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}; done
mkdir -p -- "$out/demo"
echo '{"name": "demo", "version": "1.13.0", "krab": null}' >"$out/demo/meta.json"
echo '["demo"]' >"$out/names.json"
""",
    "root/scan/static-scan": "#!/usr/bin/env bash\n",
    "root/scan/exceptions.py": "",
    "root/release/scan-record": "#!/usr/bin/env bash\necho '{\"exceptions\": '\"$1\"'}'\n",
    "root/sandbox/gate-compile": """#!/usr/bin/env bash
echo compatible >"$KRAB_RESULT"
echo '[{"software": "Demo", "version": "1.0"}]' >"$SCHEMA_RESULT"
echo '[{"group": "", "version": "v1", "kind": "Service"}]' >"$KINDS_RESULT"
if [[ -n ${BACKENDS_RESULT:-} ]]; then printf '%s\\n' reclass-rs omegaconf >"$BACKENDS_RESULT"; fi
mkdir -p -- "$OUTPUT_DIR/compiled/t"
echo 'port: 80' >"$OUTPUT_DIR/compiled/t/svc.yml"
""",
}


class Attested(unittest.TestCase):
    """PUB-4: a failed attestation lookup is tried three times before the digest counts as unattested."""

    def run_attested(self, failures, stderr=""):  # stderr: the expected output
        with tempfile.TemporaryDirectory() as tmp:
            calls = os.path.join(tmp, "calls")
            gh = os.path.join(tmp, "gh")
            with open(gh, "w", encoding="utf-8") as f:
                f.write(f"""#!/usr/bin/env bash
echo x >>{calls!r}
echo "try $(wc -l <{calls!r}): HTTP 502" >&2
(( $(wc -l <{calls!r}) > {failures} ))
""")
            os.chmod(gh, 0o755)
            root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            p = subprocess.run(["bash", "-c", f". {os.path.join(root, 'release', 'common.sh')!r} && attested ghcr.io/x/demo@sha256:0"],
                               env={**os.environ, "PATH": f"{tmp}:{os.environ['PATH']}", "ATTESTED_DELAY_SCALE": "0",
                                    "GITHUB_REPOSITORY": "o/r", "IDENTITY": "i"}, stderr=subprocess.PIPE, text=True, check=False)
            self.assertEqual(p.stderr, stderr)
            with open(calls, encoding="utf-8") as f:
                return p.returncode, len(f.readlines())

    def test_transient_failures_are_retried(self):
        self.assertEqual(self.run_attested(2), (0, 3))

    def test_missing_attestation_still_fails(self):
        self.assertEqual(self.run_attested(3, "try 3: HTTP 502\n"), (1, 3))

    def test_attested_digest_needs_one_lookup(self):
        self.assertEqual(self.run_attested(0), (0, 1))


def digest(ref):
    return "sha256:" + hashlib.sha256(ref.encode()).hexdigest()


class PublishIndex(unittest.TestCase):
    """PUB-4: release/publish-index checks four versions at a time, with fake oras, gh and yq.

    The fake oras answers `<command> ... <ref>` with the file $FAKE/<command>/<ref with / as _>."""

    REG = "ghcr.io/kadet-hub"
    TAGS: ClassVar[dict] = {"a": ["1.0.0", "latest", "1.1.0", "2.0.0"], "b": ["1.0.0", "1.0.1"], "recipes/r": ["0.1.0"]}
    FAKE_TOOLS: ClassVar[dict] = {
        "oras": '[[ $2 == push ]] && exit 0\nf=$FAKE/$1/$(tr / _ <<<"${!#}")\n'
                '[[ -f $f ]] || { echo "${!#}: not found" >&2; exit 1; }\n'
                'if [[ $3 == --output && $4 != - ]]; then cp -- "$f" "$4"; else cat -- "$f"; fi',
        "gh": 'last=${!#}\ncase $1 in api) case $2 in */commits/main) cat -- "$FAKE/main"; exit ;; */releases/latest) cat -- "$FAKE/release"; exit ;; esac\n'
              '  case $last in *"/contents/CHANGELOG.md?ref=index-"*) cat -- "$FAKE/changelog-${last##*-}" ;;\n'
              '  *) echo public ;; esac ;; attestation) echo + >>"$FAKE/log"; sleep 0.2; echo - >>"$FAKE/log"\n'
              '  ! grep -qxF -- "$3" "$FAKE/unattested" ;; esac',
        "yq": 'cat -- "${!#}"',
    }

    def publish(self, unattested="", no_config="", previous=None, changelogs=None, release=None, attempt="1", main="c" * 40):
        """Runs the job; returns its exit code, log, $GITHUB_OUTPUT, index, notes and the most gh calls at once.

        previous is the index at `latest`; changelogs maps "root" and release serials to CHANGELOG.md texts; release is
        the serial of the newest GitHub release; attempt is the run attempt and main the head of main, the run's commit
        being "c" * 40."""
        def oras(command, ref):
            return f"fake/{command}/{ref.replace('/', '_')}"

        with tempfile.TemporaryDirectory() as tmp:
            fake, root = os.path.join(tmp, "fake"), os.path.join(tmp, "root")
            shutil.copytree(os.path.join(ROOT, "release"), os.path.join(root, "release"))
            files = {"root/policy/reserved-names.txt": "index\n", "fake/unattested": "", "fake/log": "", "fake/main": main + "\n"}
            if release is not None:
                files["fake/release"] = f"index-{release}\n"
            if previous:
                d, layer = digest("index"), digest("index layer")
                files[oras("resolve", f"{self.REG}/index:latest")] = d + "\n"
                files[oras("manifest", f"{self.REG}/index@{d}")] = json.dumps({"layers": [{"digest": layer}]})
                files[oras("blob", f"{self.REG}/index@{layer}")] = json.dumps(previous)
            for key, text in (changelogs or {}).items():
                files["root/CHANGELOG.md" if key == "root" else f"fake/changelog-{key}"] = text
            files.update({f"bin/{name}": f"#!/usr/bin/env bash\n{body}\n" for name, body in self.FAKE_TOOLS.items()})
            for path, tags in self.TAGS.items():
                kind, name, pkg = ("recipe" if "/" in path else "generator"), path.split("/")[-1], f"{self.REG}/{path}"
                files[f"root/{kind}s/{name}.yaml"] = '{"yanked": {"1.0.1": "broken"}}'
                files[oras("repo", pkg)] = "\n".join(tags) + "\n"
                for v in (v for v in tags if v != "latest"):
                    d, cfg = digest(f"{pkg}:{v}"), digest(f"config {pkg}:{v}")
                    files[oras("resolve", f"{pkg}:{v}")] = d + "\n"
                    files[oras("manifest", f"{pkg}@{d}")] = json.dumps({"artifactType": f"application/vnd.kadet-hub.{kind}.v1",
                                                                         "config": {"digest": cfg}})
                    if f"{path}:{v}" != no_config:
                        files[oras("blob", f"{pkg}@{cfg}")] = json.dumps(version(name, v)["meta"])
                    if f"{path}:{v}" == unattested:
                        files["fake/unattested"] = f"oci://{pkg}@{d}\n"
            for rel, text in files.items():
                path = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                if rel.startswith("bin/"):
                    os.chmod(path, 0o755)
            result = {k: os.path.join(tmp, k) for k in ("output", "index.json", "notes.md")}
            open(result["output"], "w").close()
            p = subprocess.run([os.path.join(root, "release", "publish-index")], capture_output=True, text=True,
                               env=dict(os.environ, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], FAKE=fake,
                                        REGISTRY=self.REG, IDENTITY="i", GITHUB_REPOSITORY="kadet-hub/registry", GH_TOKEN="x",
                                        PACKAGES_API="orgs/kadet-hub", ATTESTED_DELAY_SCALE="0", GITHUB_OUTPUT=result["output"],
                                        INDEX_OUT=result["index.json"], NOTES_OUT=result["notes.md"],
                                        GITHUB_RUN_ATTEMPT=attempt, GITHUB_SHA="c" * 40), check=False)
            texts = {}
            for k, path in result.items():
                if os.path.exists(path):
                    with open(path, encoding="utf-8") as f:
                        texts[k] = f.read()
            running = peak = 0
            with open(os.path.join(fake, "log"), encoding="utf-8") as f:
                for line in f:
                    running += 1 if line.strip() == "+" else -1
                    peak = max(peak, running)
        out = dict(line.split("=", 1) for line in texts["output"].splitlines())
        return p.returncode, p.stdout + p.stderr, out, texts.get("index.json"), texts.get("notes.md"), peak

    def test_same_index_as_sequential_checks(self):
        rc, log, out, index, notes_text, peak = self.publish()
        self.assertEqual(rc, 0, log)
        self.assertEqual((out["publish"], out["serial"]), ("true", "1"))
        self.assertTrue(1 < peak <= 4, peak)
        # The versions in tag order, as the sequential job read them.
        versions = {"generator": [], "recipe": []}
        for path, tags in self.TAGS.items():
            versions["recipe" if "/" in path else "generator"] += [
                dict(version(path.split("/")[-1], v), digest=digest(f"{self.REG}/{path}:{v}")) for v in tags if v != "latest"]
        yanked = {"yanked": {"1.0.1": "broken"}}
        expected = build(versions["generator"], {"a": yanked, "b": yanked}, None,
                         json.loads(index)["generators"]["a"]["1.0.0"]["published"], versions["recipe"], {"r": yanked})
        self.assertEqual(index, json.dumps(expected, sort_keys=True, indent=1))
        self.assertEqual(notes_text, notes(None, expected))

    def test_changelog_sections_since_the_previous_release(self):  # CON-10
        previous = build([version("a", "1.0.0")], {"a": {}}, None, NOW)
        released = "# Changelog\n\n## 2026-11-05: a (#1)\n\nA.\n"
        current = "# Changelog\n\n## 2026-11-06: b (#2)\n\nB.\n\n## 2026-11-05: a (#1)\n\nA.\n"
        rc, log, out, index, notes_text, _ = self.publish(previous=previous, changelogs={"root": current, 1: released}, release=1)
        self.assertEqual((rc, out["serial"]), (0, "2"), log)
        self.assertEqual(notes_text, notes(previous, json.loads(index))
                         + "\nConsumer workflow changes (CHANGELOG.md):\n\n## 2026-11-06: b (#2)\n\nB.\n")
        # No CHANGELOG.md at the previous release's tag: the notes leave the sections out and the run warns.
        rc, log, out, index, notes_text, _ = self.publish(previous=previous, changelogs={"root": current}, release=1)
        self.assertEqual(rc, 0, log)
        self.assertEqual(notes_text, notes(previous, json.loads(index)))
        self.assertIn("::warning::CHANGELOG.md of the previous index release not read", log)

    def test_changelog_since_the_newest_release(self):  # CON-10, PUB-12
        # Serial 2 got no GitHub release; serial 3's notes list what serial 2's would have.
        one = build([version("a", "1.0.0")], {"a": {}}, None, NOW)
        two = build([version("a", "1.0.0"), version("a", "1.1.0")], {"a": {}}, one, NOW)
        released = "# Changelog\n\n## 2026-11-05: a (#1)\n\nA.\n"
        current = "# Changelog\n\n## 2026-11-07: c (#3)\n\nC.\n\n## 2026-11-06: b (#2)\n\nB.\n\n" + released[len("# Changelog\n\n"):]
        rc, log, out, _, notes_text, _ = self.publish(previous=two, changelogs={"root": current, 1: released}, release=1)
        self.assertEqual((rc, out["serial"]), (0, "3"), log)
        self.assertTrue(notes_text.endswith("\nConsumer workflow changes (CHANGELOG.md):\n\n## 2026-11-07: c (#3)\n\nC.\n\n"
                                            "## 2026-11-06: b (#2)\n\nB.\n"), notes_text)

    def test_unchanged_index_keeps_its_serial(self):  # PUB-17
        index = json.loads(self.publish()[3])
        rc, log, out, _, _, _ = self.publish(previous=index)
        self.assertEqual((rc, out["publish"], out["serial"]), (0, "false", "1"), log)

    def test_rerun_of_an_old_commit_does_not_publish(self):  # PUB-16
        rc, log, out, index, _, _ = self.publish(attempt="2", main="d" * 40)
        self.assertEqual(rc, 1, log)
        self.assertIn(f"PUB-16: attempt 2 of a run at {'c' * 40}, main is at {'d' * 40}", log)
        self.assertEqual(out, {})
        self.assertIsNone(index)
        # A re-run while main has not moved, and a first attempt behind main, publish.
        for attempt, main in (("2", "c" * 40), ("1", "d" * 40)):
            with self.subTest(attempt=attempt, main=main):
                rc, log, out, _, _, _ = self.publish(attempt=attempt, main=main)
                self.assertEqual((rc, out["publish"]), (0, "true"), log)

    def test_only_new_digests_are_checked(self):  # PUB-4b
        def listed(name, v, pkg):
            return dict(version(name, v), digest=digest(f"{self.REG}/{pkg}:{v}"))
        previous = build([listed("a", "1.0.0", "a")], {"a": {}}, None, NOW, [listed("r", "0.1.0", "recipes/r")], {"r": {}})
        for unattested, code in (("a:1.0.0", 0), ("recipes/r:0.1.0", 0), ("a:1.1.0", 1)):
            with self.subTest(unattested=unattested):
                rc, log, *_ = self.publish(unattested=unattested, previous=previous)
                self.assertEqual(rc, code, log)
        # The tag moved since the previous index.
        moved = build([dict(version("a", "1.0.0"), digest=digest("other"))], {"a": {}}, None, NOW)
        rc, log, *_ = self.publish(unattested="a:1.0.0", previous=moved)
        self.assertEqual(rc, 1, log)
        self.assertIn(f"PUB-4: {self.REG}/a:1.0.0 (", log)

    def test_any_failed_check_fails_the_job(self):
        cfg = digest(f"config {self.REG}/a:1.1.0")
        for kwargs, message in (
                ({"unattested": "b:1.0.1"},
                 f"PUB-4: {self.REG}/b:1.0.1 ({digest(self.REG + '/b:1.0.1')}) has no marketplace attestation"),
                ({"no_config": "a:1.1.0"}, f"{self.REG}/a@{cfg}: not found")):
            with self.subTest(**kwargs):
                rc, log, out, index, _, _ = self.publish(**kwargs)
                self.assertEqual(rc, 1, log)
                self.assertIn(message, log)
                self.assertNotIn("publish", out)
                self.assertIsNone(index)


class VerifyIndex(unittest.TestCase):
    """PUB-4c: release/verify-index with fake oras and gh."""

    REG = "ghcr.io/kadet-hub"

    def verify(self, *unattested):
        versions = [dict(version("a", v), digest=digest(f"a:{v}")) for v in ("1.0.0", "1.1.0", "1.2.0")]
        index = build(versions, {"a": {"yanked": {"1.1.0": "broken"}}}, None, NOW, [dict(version("r", "0.1.0"), digest=digest("r"))], {"r": {}})
        refs = {"index": f"{self.REG}/index@sha256:1", "a:1.0.0": f"{self.REG}/a@{digest('a:1.0.0')}", "a:1.1.0": f"{self.REG}/a@{digest('a:1.1.0')}",
                "a:1.2.0": f"{self.REG}/a@{digest('a:1.2.0')}", "r": f"{self.REG}/recipes/r@{digest('r')}"}
        with tempfile.TemporaryDirectory() as tmp:
            files = {"oras": "case $1 in resolve) echo sha256:1 ;; manifest) echo '{\"layers\": [{\"digest\": \"sha256:2\"}]}' ;;\n"
                             '  blob) cat -- "$FAKE/index.json" ;; esac',
                     "gh": '! grep -qxF -- "$3" "$FAKE/unattested"'}
            files = {name: f"#!/usr/bin/env bash\n{body}\n" for name, body in files.items()}
            files.update({"index.json": json.dumps(index), "unattested": "".join(f"oci://{refs[k]}\n" for k in unattested)})
            for name, text in files.items():
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(text)
                os.chmod(os.path.join(tmp, name), 0o755)
            p = subprocess.run([os.path.join(ROOT, "release", "verify-index")], capture_output=True, text=True, check=False,
                               env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], FAKE=tmp, REGISTRY=self.REG, IDENTITY="i",
                                        GITHUB_REPOSITORY="kadet-hub/registry", ATTESTED_DELAY_SCALE="0"))
            return p.returncode, p.stdout + p.stderr

    def test_attested_index_passes(self):
        for unattested in ((), ("a:1.1.0",)):  # INC-1: a yanked version's artifact may be gone
            with self.subTest(unattested=unattested):
                self.assertEqual(self.verify(*unattested), (0, "PUB-4c: 3 versions have their attestation\n"))

    def test_every_missing_attestation_is_named(self):
        rc, log = self.verify("a:1.0.0", "r")
        self.assertEqual(rc, 1, log)
        for name in ("a:1.0.0", "recipes/r:0.1.0"):
            self.assertIn(f"PUB-4c: {self.REG}/{name} (sha256:", log)
        self.assertNotIn("a:1.2.0", log)
        rc, log = self.verify("index")
        self.assertEqual(rc, 1, log)
        self.assertIn("index:latest (sha256:1) has no marketplace attestation", log)


class VerifyLive(unittest.TestCase):
    """PUB-17: release/verify-live with fake curl, oras and gh."""

    def verify(self, live="c0ffee", fails=0, serial=7, attested=True, run_serial="7"):
        """Runs the script for a run at c0ffee with serial 7; the site's file holds live after fails failed requests."""
        with tempfile.TemporaryDirectory() as tmp:
            tools = {"curl": f'echo "${{!#}}" >>"$FAKE/requests"\n(( $(wc -l <"$FAKE/requests") > {fails} )) && echo {live}',
                     "oras": "case $1 in resolve) echo sha256:1 ;; manifest) echo '{\"layers\": [{\"digest\": \"sha256:2\"}]}' ;;\n"
                             f"  blob) echo '{{\"serial\": {serial}}}' ;; esac",
                     "gh": f"exit {0 if attested else 1}"}
            for name, body in tools.items():
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(f"#!/usr/bin/env bash\n{body}\n")
                os.chmod(os.path.join(tmp, name), 0o755)
            p = subprocess.run([os.path.join(ROOT, "release", "verify-live"), "https://site.example/"], capture_output=True, text=True,
                               env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], FAKE=tmp, REGISTRY="ghcr.io/kadet-hub",
                                        IDENTITY="i", GITHUB_REPOSITORY="kadet-hub/registry", GITHUB_RUN_ID="42", GITHUB_RUN_ATTEMPT="2", GITHUB_SHA="c0ffee",
                                        RUN_SERIAL=run_serial, ATTESTED_DELAY_SCALE="0", LIVE_DELAY_SCALE="0"), check=False)
            open(os.path.join(tmp, "requests"), "a").close()
            with open(os.path.join(tmp, "requests"), encoding="utf-8") as f:
                return p.returncode, p.stdout + p.stderr, f.read().splitlines()

    def test_live_site_and_index_pass(self):
        for kwargs, requests in (({}, 1), ({"fails": 3}, 4), ({"serial": 8}, 1)):  # a newer index after a rollback
            with self.subTest(**kwargs):
                rc, log, urls = self.verify(**kwargs)
                self.assertEqual((rc, urls), (0, [f"https://site.example/deploy-42.txt?2-{20 - n}" for n in range(requests)]), log)

    def test_other_site_or_index_fails(self):
        for kwargs, message in (({"live": "decade"}, "the live site is not the one of this run"), ({"fails": 99}, "the live site is not"),
                                ({"serial": 6}, "has serial 6, this run has 7"), ({"attested": False}, "has no marketplace attestation"),
                                ({"run_serial": ""}, "PUB-17: the index job gave no serial")):
            with self.subTest(**kwargs):
                rc, log, _ = self.verify(**kwargs)
                self.assertEqual(rc, 1, log)
                self.assertIn(message, log)


class BuildAll(unittest.TestCase):
    """PUB-7, PUB-9 to PUB-11, CMP-4: release/build-all merges the gate's results into meta.json."""

    setUp = OutputDiff.setUp

    def test_meta_records_the_results_of_the_compile_gate(self):
        for rel, text in BUILD_FAKES.items():
            path = os.path.join(self.tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(path, 0o755)
        out = os.path.join(self.tmp, "out")
        subprocess.run([os.path.join(self.root, "release", "build-all"), out], env=self.env, check=True, capture_output=True)
        with open(os.path.join(out, "demo", "meta.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f), {
                "name": "demo", "version": "1.13.0", "krab": "compatible", "scan": {"exceptions": 0},
                "compatibility": [{"software": "Demo", "version": "1.0"}],
                "output_diff": {"base": None, "error": "no earlier listed version"},
                "kinds": [{"group": "", "version": "v1", "kind": "Service"}],
                "backends": ["reclass-rs", "omegaconf"]})

    def test_root_license_next_to_the_tree(self):  # PUB-15
        fakes = {
            # The generator's commit has a root LICENSE, the recipe's has none.
            "bin/git": "#!/usr/bin/env bash\nfor a; do [[ $a != d*:LICENSE ]] || exit 1; [[ $a != *:LICENSE ]] || echo \"license at $a\"; done\n",
            "bin/docker": """#!/usr/bin/env bash
for a; do
  [[ $a == type=bind,src=*,dst=/src,readonly ]] && src=${a#type=bind,src=} && src=${src%,dst=/src,readonly}
  [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}
done
(cd -- "$src" && grep -r . --include=LICENSE --include='*.LICENSE' .) >"$out/licenses.txt"
echo '[]' >"$out/names.json"
""",
        }
        for rel, text in fakes.items():
            with open(os.path.join(self.tmp, rel), "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(os.path.join(self.tmp, rel), 0o755)
        out = os.path.join(self.tmp, "out")
        subprocess.run([os.path.join(self.root, "release", "build-all"), out], env=self.env, check=True, capture_output=True)
        with open(os.path.join(out, "licenses.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), f"./demo.LICENSE:license at {'c' * 40}:LICENSE\n")

    def test_only_untagged_versions_reach_the_sign_matrix(self):  # PUB-16
        docker = """#!/usr/bin/env bash
for a; do [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}; done
for n in demo other; do mkdir -p -- "$out/$n"; echo "{\\"name\\": \\"$n\\", \\"version\\": \\"1.13.0\\"}" >"$out/$n/meta.json"; done
echo '["demo", "other"]' >"$out/names.json"
"""
        for rel, text in dict(BUILD_FAKES, **{"bin/docker": docker}).items():
            path = os.path.join(self.tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(path, 0o755)
        out = os.path.join(self.tmp, "out")
        for tagged, new in (("ghcr.io/kadet-hub/other:1.13.0", ["demo"]),
                            ("ghcr.io/kadet-hub/demo:1.13.0 ghcr.io/kadet-hub/other:1.13.0", [])):
            with self.subTest(new=new):
                shutil.rmtree(out, ignore_errors=True)
                p = subprocess.run([os.path.join(self.root, "release", "build-all"), out], env=dict(self.env, FAKE_TAGGED=tagged),
                                   check=True, capture_output=True, text=True)
                with open(os.path.join(out, "new.json"), encoding="utf-8") as f:
                    self.assertEqual(json.load(f), new)
                self.assertEqual(p.stdout.count("published, not compiled"), 2 - len(new), p.stdout)

    def build_recipe(self, source, renders_rc=0, rev="d" * 40, declared=None):  # REC-12, REC-13, REC-18
        recipe = {"pins": [f"ghcr.io/kadet-hub/kubernetes:1.9.0@sha256:{'a' * 64}", f"ghcr.io/kadet-hub/certmanager:1.0.2@sha256:{'b' * 64}"],
                  "recipes": {"other": {"rule": "REC-16", "version": "1.0.0", "digest": "sha256:" + "d" * 64},
                              "req": {"rule": "REC-17", "version": "2.0.0", "digest": "sha256:" + "e" * 64}},
                  "included": ["other"], "required": {"req": []}, "source": ["Source: x"], "level": ["Level: x"],
                  "description": "Demo recipe.", "license": "Apache-2.0", "declared": declared}
        fields = {"source": source, "level": "deploys", "kinds": [{"group": "", "version": "v1", "kind": "Service"}],
                  "images": ["quay.io/jetstack/cert-manager-controller:v1.21.2@sha256:" + "f" * 64]}
        sec12 = ("SEC-12: rbac-admin: compiled/demo/rbac.yml: ClusterRole x\nSEC-12: admission-webhook: compiled/demo/w.yml: x\n"
                 "SEC-12: rbac-admin: compiled/demo/rbac.yml: ClusterRole y\nSEC-12: host-path: compiled/other/x.yml: x\n"
                 "SEC-12: unparsed output compiled/demo/notes.txt (*)\n")
        log = os.path.join(self.tmp, "log")
        fakes = {
            "bin/docker": """#!/usr/bin/env bash
for a; do
  [[ $a == -c ]] && { cat -- "$FAKE_FIELDS"; exit; }
  [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}
done
mkdir -p -- "$out/recipes/demo"
echo "{\\"name\\": \\"demo\\", \\"version\\": \\"1.0.0\\", \\"tree\\": \\"t\\", \\"owners\\": [1]}" >"$out/recipes/demo/meta.json"
echo '["recipes/demo"]' >"$out/names.json"
""",
            "root/gate/recipe-renders": f"""#!/usr/bin/env bash
echo "recipe-renders $1 $2 $3 GH_TOKEN=${{GH_TOKEN:-unset}}" >>"$FAKE_LOG"
exit {renders_rc}
""",
            "root/release/scan-record": "#!/usr/bin/env bash\necho '{\"exceptions\": '\"$1\"', \"for\": \"'\"$2\"'\"}'\n",
        }
        for rel, text in fakes.items():
            with open(os.path.join(self.tmp, rel), "w", encoding="utf-8") as f:
                f.write(text)
            os.chmod(os.path.join(self.tmp, rel), 0o755)
        with open(os.path.join(self.root, "recipes", "demo.yaml"), "w", encoding="utf-8") as f:
            f.write(f"source:\n  repo: {REPO}\n  path: demo\n  tag: demo-v1.0.0\n  sha: {rev}\n")
        for name, data in (("recipe.json", recipe), ("fields.json", fields)):
            with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as f:
                json.dump(data, f)
        out = os.path.join(self.tmp, "out")
        shutil.rmtree(out, ignore_errors=True)
        open(log, "w").close()
        p = subprocess.run([os.path.join(self.root, "release", "build-all"), out], capture_output=True, text=True,
                           env=dict(self.env, FAKE_LOG=log, FAKE_RECIPE_JSON=os.path.join(self.tmp, "recipe.json"),
                                    FAKE_FIELDS=os.path.join(self.tmp, "fields.json"), FAKE_SEC12=sec12, RECIPES_CHECK=self.tmp), check=False)
        with open(log, encoding="utf-8") as f:
            calls = f.read().splitlines()
        if p.returncode:
            return p, calls, None
        with open(os.path.join(out, "recipes", "demo", "meta.json"), encoding="utf-8") as f:
            return p, calls, json.load(f)

    def test_recipe_record(self):
        chart = ["chart", ["quay.io/jetstack/charts/cert-manager", "v1.21.2", "sha256:" + "c" * 64]]
        p, calls, meta = self.build_recipe(chart)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(meta, {
            "name": "demo", "version": "1.0.0", "tree": "t", "owners": [1], "description": "Demo recipe.", "license": "Apache-2.0",
            "level": "deploys", "chart": {"repo": "quay.io/jetstack/charts/cert-manager", "version": "v1.21.2", "digest": "sha256:" + "c" * 64},
            # The pins of the recipe and its included recipes; the included recipes, not the required ones (AC-14).
            "generators": [{"name": "kubernetes", "version": "1.9.0", "digest": "sha256:" + "a" * 64},
                           {"name": "certmanager", "version": "1.0.2", "digest": "sha256:" + "b" * 64}],
            "includes": [{"name": "other", "version": "1.0.0", "digest": "sha256:" + "d" * 64}],
            # DEC-23: the matches in the recipe's own output, once each.
            "output_capabilities": ["admission-webhook", "rbac-admin"],
            "kinds": [{"group": "", "version": "v1", "kind": "Service"}],
            # REC-12: the images of the recipe's own output, for the SBOM.
            "images": ["quay.io/jetstack/cert-manager-controller:v1.21.2@sha256:" + "f" * 64],
            "scan": {"exceptions": 0, "for": "recipe"}, "output_diff": {"base": None, "error": "no earlier listed version"}})
        # Only the recipe checks get the token; the renders proof runs on what they wrote.
        dirs = calls[1].split()[1:4]
        self.assertEqual((calls[0], dirs[1], calls[1].split()[-1]), (f"recipe-checks {'d' * 40} GH_TOKEN=x", "demo", "GH_TOKEN=unset"))
        self.assertEqual((os.path.basename(dirs[0]), os.path.basename(dirs[2])), ("recipes", "proof"))
        http = ["http", ["https://kubernetes-sigs.github.io/external-dns", "external-dns", "1.23.0", "sha256:" + "c" * 64]]
        self.assertEqual(self.build_recipe(http)[2]["chart"], {"repo": "https://kubernetes-sigs.github.io/external-dns/external-dns",
                                                                "version": "1.23.0", "digest": "sha256:" + "c" * 64})
        manifest = ["manifest", ["rabbitmq/cluster-operator", "v2.23.1", "cluster-operator.yml", "sha256:" + "c" * 64]]
        self.assertEqual(self.build_recipe(manifest)[2]["manifest"], {
            "url": "https://github.com/rabbitmq/cluster-operator/releases/download/v2.23.1/cluster-operator.yml", "digest": "sha256:" + "c" * 64})
        for source in (["design", ["docker.io/library/rabbitmq", "4.3.6-management", "sha256:" + "c" * 64]], None):
            meta = self.build_recipe(source)[2]
            self.assertEqual(("chart" in meta, "manifest" in meta, meta["level"]), (False, False, "deploys"))
        # REC-18: recipe.yaml's keys when the version has the file, neither key without it.
        self.assertEqual(("required" in meta, "backends" in meta), (False, False))
        required = [{"path": "applications.demo.password", "description": "Password of the demo.", "secret": True}]
        meta = self.build_recipe(None, declared={"backends": ["omegaconf"], "required": required})[2]
        self.assertEqual((meta["backends"], meta["required"]), (["omegaconf"], required))

    def results(self):
        """names.json, new.json and failed.json of the last run."""
        out = []
        for name in ("names", "new", "failed"):
            with open(os.path.join(self.tmp, "out", f"{name}.json"), encoding="utf-8") as f:
                out.append(json.load(f))
        return out

    def test_recipe_checks_and_renders_leave_the_recipe_out(self):  # REC-12, PUB-18
        p, _, _ = self.build_recipe(None, renders_rc=1)
        self.assertEqual((p.returncode, self.results()), (0, [[], [], ["recipes/demo"]]), p.stderr)
        self.assertIn("REC-12: recipe demo 1.0.0: the renders proof failed", p.stdout)
        p, calls, _ = self.build_recipe(None, rev="failing")
        self.assertEqual((p.returncode, self.results()), (0, [[], [], ["recipes/demo"]]), p.stderr)
        self.assertIn("REC-12: recipe demo 1.0.0: the checks failed", p.stdout)
        self.assertEqual(len(calls), 1)

    def test_failed_version_is_left_out(self):  # PUB-18
        docker = """#!/usr/bin/env bash
for a; do [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}; done
for n in demo later tagged; do mkdir -p -- "$out/$n"; echo "{\\"name\\": \\"$n\\", \\"version\\": \\"1.13.0\\"}" >"$out/$n/meta.json"; done
echo '["demo", "later", "tagged"]' >"$out/names.json"
"""
        # The charts of demo do not match; its scan record would fail too, had the subshell gone on.
        for broken in ("root/gate/fetch-charts", "root/release/scan-record"):
            with self.subTest(broken=broken):
                fakes = dict(BUILD_FAKES, **{"bin/docker": docker, "root/gate/fetch-charts": FAKES["root/gate/fetch-charts"],
                                            "root/generators/later.yaml": FAKES["root/generators/demo.yaml"]})
                counter = os.path.join(self.tmp, "calls")
                fakes[broken] = f"#!/usr/bin/env bash\necho x >>{counter}\n(( $(wc -l <{counter}) > 1 )) || exit 1\n" + fakes[broken].split("\n", 1)[1]
                for rel, text in fakes.items():
                    path = os.path.join(self.tmp, rel)
                    os.makedirs(os.path.dirname(path), exist_ok=True)
                    with open(path, "w", encoding="utf-8") as f:
                        f.write(text)
                    os.chmod(path, 0o755)
                for path in (counter, os.path.join(self.tmp, "out")):
                    subprocess.run(["rm", "-rf", path], check=True)
                p = subprocess.run([os.path.join(self.root, "release", "build-all"), os.path.join(self.tmp, "out")], text=True,
                                   env=dict(self.env, FAKE_TAGGED="ghcr.io/kadet-hub/tagged:1.13.0"), capture_output=True, check=False)
                self.assertEqual((p.returncode, self.results()), (0, [["later", "tagged"], ["later"], ["demo"]]), p.stdout + p.stderr)
                self.assertIn("PUB-18: demo 1.13.0: left out of this release", p.stdout)

    def test_unreachable_source_is_left_out(self):  # PUB-18
        calls = os.path.join(self.tmp, "fetches")
        for fails, sources in ((2, ["demo", "recipes/demo"]), (3, ["recipes/demo"])):  # the third try succeeds, or the generator stays without a source
            with self.subTest(fails=fails):
                with open(os.path.join(self.tmp, "bin", "git"), "w", encoding="utf-8") as f:
                    f.write(f"#!/usr/bin/env bash\nfor a; do [[ $a == fetch ]] || continue\n  echo x >>{calls}\n"
                            f"  (( $(wc -l <{calls}) > {fails} )) || exit 128\ndone\n")
                with open(os.path.join(self.tmp, "bin", "docker"), "w", encoding="utf-8") as f:
                    f.write("""#!/usr/bin/env bash
for a; do
  [[ $a == type=bind,src=*,dst=/src,readonly ]] && src=${a#type=bind,src=} && src=${src%,dst=/src,readonly}
  [[ $a == type=bind,src=*,dst=/out ]] && out=${a#type=bind,src=} && out=${out%,dst=/out}
done
(cd -- "$src" && find . -name rev | sort) >"$out/sources.txt"
echo '[]' >"$out/names.json"
""")
                os.chmod(os.path.join(self.tmp, "bin", "docker"), 0o755)
                out = os.path.join(self.tmp, "out")
                for path in (calls, out):
                    subprocess.run(["rm", "-rf", path], check=True)
                subprocess.run([os.path.join(self.root, "release", "build-all"), out], env=dict(self.env, ATTESTED_DELAY_SCALE="0"),
                               check=True, capture_output=True)
                with open(os.path.join(out, "sources.txt"), encoding="utf-8") as f:
                    self.assertEqual(f.read().split(), [f"./{s}/rev" for s in sources])

    def test_left_out_entries_turn_only_the_run_red(self):  # PUB-18
        with open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8") as f:
            workflow = f.read()
        self.assertIn("if: needs.build.outputs.failed != '[]'", workflow)
        self.assertEqual(workflow.count("left-out"), 1)  # no job needs it


class ScanRecord(unittest.TestCase):
    """PUB-7, REC-12: release/scan-record lists the checks of the run, a recipe's with check and kind."""

    def record(self, *args):
        with tempfile.TemporaryDirectory() as tmp:
            with open(os.path.join(tmp, "gitleaks"), "w", encoding="utf-8") as f:
                f.write("#!/usr/bin/env bash\necho 8.30.1\n")
            os.chmod(os.path.join(tmp, "gitleaks"), 0o755)
            p = subprocess.run([os.path.join(ROOT, "release", "scan-record"), *args], capture_output=True, text=True, check=True,
                               env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], GITHUB_SHA="c" * 40,
                                        GITHUB_SERVER_URL="https://github.com", GITHUB_REPOSITORY="kadet-hub/registry", GITHUB_RUN_ID="1"))
        return json.loads(p.stdout)["checks"]

    def test_recipe_checks(self):
        generator, recipe = self.record("0"), self.record("0", "recipe")
        with open(os.path.join(ROOT, ".github", "actions", "setup-check", "action.yml"), encoding="utf-8") as f:
            check = re.search(r"CHECK_VERSION: check-v(\S+)", f.read()).group(1)
        with open(os.path.join(ROOT, ".github", "actions", "setup-kind", "action.yml"), encoding="utf-8") as f:
            kind = re.search(r"KIND_VERSION: (\S+)", f.read()).group(1)
        self.assertEqual(recipe, generator + [{"id": "lint", "tool": f"check {check}"},
                                              {"id": "renders", "tool": f"check {check}, kind {kind}"}])
        self.assertEqual([c["id"] for c in generator][-1], "ci-env")


class Recipe(unittest.TestCase):
    """REC-11, PUB-15: release/sign with git on a real repository and a fake registry."""

    setUp = OutputDiff.setUp
    FILES: ClassVar[dict] = {"LICENSE": "Apache License\n", "demo/init.yml": "classes: [.demo]\n", "demo/README.md": "# demo\n",
             "demo/vendor/crds.yaml": "kind: CRD\n", "demo/tests/target.yml": "classes: [recipes.demo]\n",
             "demo/tests/smoke": "#!/bin/sh\n", "other/init.yml": "{}\n", "gen/kapitan-generator.yaml": "name: gen\n",
             "gen/schemas/core/secret_v1.json": "{}\n"}

    def commit(self, remove=()):
        repo = os.path.join(self.tmp, "repo")
        if not os.path.isdir(repo):
            for rel, text in self.FILES.items():
                os.makedirs(os.path.dirname(os.path.join(repo, rel)), exist_ok=True)
                with open(os.path.join(repo, rel), "w", encoding="utf-8") as f:
                    f.write(text)
            os.chmod(os.path.join(repo, "demo/tests/smoke"), 0o755)
            # init and fetch do nothing; every other git call reads the repository.
            with open(os.path.join(self.tmp, "bin", "git"), "w", encoding="utf-8") as f:
                f.write(f"""#!/usr/bin/env bash
args=()
for a; do
  case $a in init | fetch) exit 0 ;; --git-dir=*) a=--git-dir={repo}/.git ;; esac
  args+=("$a")
done
exec {shutil.which("git")} "${{args[@]}}"
""")
        for rel in remove:
            os.remove(os.path.join(repo, rel))
        git_tree(repo)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "t"], cwd=repo,
                       check=True, env=GIT_ENV)
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, env=GIT_ENV, capture_output=True, text=True).stdout.strip()

    def sign(self, name, sha, tar, tree=None, schemas=None):
        """Signs the tar's files {path: text} as <name> at sha; tree defaults to the ID of the shipped tree without LICENSE."""
        base = name.removeprefix("recipes/")
        path = "demo" if name.startswith("recipes/") else "gen"
        entry = os.path.join(self.root, f"{name}.yaml" if name.startswith("recipes/") else f"generators/{name}.yaml")
        with open(entry, "w", encoding="utf-8") as f:
            f.write(f"source:\n  repo: {REPO}\n  path: {path}\n  tag: {base}-v1.0.0\n  sha: {sha}\n")
        built = os.path.join(self.tmp, "built", name)
        shutil.rmtree(os.path.join(self.tmp, "built"), ignore_errors=True)
        os.makedirs(built)
        content = {p: (False, t.encode()) for p, t in tar.items()}
        write_tar(content, os.path.join(built, f"{base}.tar"))
        shipped = {p[len(path) + 1:]: (False, t.encode()) for p, t in self.FILES.items() if p.startswith(path + "/") and "/tests/" not in p}
        meta = {"name": base, "version": "1.0.0", "tree": tree or tree_id(shipped), "license": "Apache-2.0", "description": "Demo",
                "source": {"repo": REPO, "path": path, "tag": f"{base}-v1.0.0", "sha": sha}}
        with open(os.path.join(built, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(meta, f)
        if schemas is not None:
            with open(os.path.join(built, "schemas.json"), "w", encoding="utf-8") as f:
                json.dump(schemas, f)
        outputs, pushed = os.path.join(self.tmp, "outputs"), os.path.join(self.tmp, "manifest.json")
        open(outputs, "w").close()
        if os.path.exists(pushed):
            os.remove(pushed)
        p = subprocess.run([os.path.join(self.root, "release", "sign"), name, built], capture_output=True, text=True,
                           env=dict(self.env, GITHUB_OUTPUT=outputs, FAKE_PUSHED=pushed), cwd=self.root, check=False)
        with open(outputs, encoding="utf-8") as f:
            out = dict(line.rstrip("\n").split("=", 1) for line in f)
        if not os.path.exists(pushed):
            return p, out, None
        with open(pushed, encoding="utf-8") as f:
            return p, out, json.load(f)

    def test_sign(self):
        sha = self.commit()
        shipped = {p[5:]: t for p, t in self.FILES.items() if p.startswith("demo/") and "/tests/" not in p}
        p, out, manifest = self.sign("recipes/demo", sha, dict(shipped, LICENSE=self.FILES["LICENSE"]))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual((out["publish"], out["ref"], out["version"]), ("true", "ghcr.io/kadet-hub/recipes/demo", "1.0.0"))
        self.assertEqual((manifest["artifactType"], manifest["config"]["mediaType"], manifest["layers"][0]["mediaType"],
                          manifest["layers"][0]["annotations"]["org.opencontainers.image.title"]),
                         ("application/vnd.kadet-hub.recipe.v1", "application/vnd.kadet-hub.recipe.config.v1+json",
                          "application/vnd.oci.image.layer.v1.tar", "demo.tar"))
        with open(out["sbom"], encoding="utf-8") as f:
            self.assertEqual(sorted(x["fileName"] for x in json.load(f)["files"]),
                             ["./LICENSE", "./README.md", "./init.yml", "./vendor/crds.yaml"])
        # A tar that ships tests/, or lacks the root LICENSE (PUB-15), is not the tree without its tests entry
        # plus the LICENSE, and nothing is pushed.
        tests = {p[5:]: t for p, t in self.FILES.items() if p.startswith("demo/tests/")}
        for tar in (dict(shipped, LICENSE=self.FILES["LICENSE"], **tests), shipped, dict(shipped, LICENSE="Other\n")):
            p, out, manifest = self.sign("recipes/demo", sha, tar)
            self.assertEqual((p.returncode, manifest), (1, None))
            self.assertIn("PUB-1: recipes/demo 1.0.0: tar tree", p.stdout)
        # meta.json names the shipped tree without the LICENSE (PUB-15), as REC-16 looks it up.
        tar = dict(shipped, LICENSE=self.FILES["LICENSE"])
        p, _, manifest = self.sign("recipes/demo", sha, tar, tree=tree_id({k: (False, v.encode()) for k, v in tar.items()}))
        self.assertEqual((p.returncode, manifest), (1, None))

    def test_sign_generator(self):  # PUB-15, PUB-8
        sha = self.commit()
        shipped = {p[4:]: t for p, t in self.FILES.items() if p.startswith("gen/")}
        p, out, _ = self.sign("gen", sha, dict(shipped, LICENSE=self.FILES["LICENSE"]),
                              schemas={"dir": "schemas", "sources": {"core": {"software": "Kubernetes"}}})
        self.assertEqual((p.returncode, out["publish"]), (0, "true"), p.stdout + p.stderr)
        with open(out["sbom"], encoding="utf-8") as f:
            self.assertEqual([x["name"] for x in json.load(f)["packages"]], ["gen", "Kubernetes"])
        p, _, manifest = self.sign("gen", sha, shipped)
        self.assertEqual((p.returncode, manifest), (1, None))
        sha = self.commit(remove=["LICENSE"])
        p, _, manifest = self.sign("gen", sha, shipped)
        self.assertEqual((p.returncode, manifest), (1, None))
        self.assertIn("PUB-15: gen 1.0.0: no LICENSE in the tree or at the repository root", p.stdout)


class VerifyPublished(unittest.TestCase):
    """PUB-16: release/verify-published runs release/sign's checks on the built names new.json does not list."""

    setUp = OutputDiff.setUp
    FILES = Recipe.FILES
    commit = Recipe.commit

    def verify(self, sha, tar, new=(), tagged="ghcr.io/kadet-hub/gen:1.0.0", attested=True):
        """Runs the job on gen at sha, built with the tar's files {path: text}, and on the names in new, built as empty directories."""
        with open(os.path.join(self.root, "generators", "gen.yaml"), "w", encoding="utf-8") as f:
            f.write(f"source:\n  repo: {REPO}\n  path: gen\n  tag: gen-v1.0.0\n  sha: {sha}\n")
        built = os.path.join(self.tmp, "built")
        shutil.rmtree(built, ignore_errors=True)
        for name in ("gen", *new):
            os.makedirs(os.path.join(built, name))
        write_tar({p: (False, t.encode()) for p, t in tar.items()}, os.path.join(built, "gen", "gen.tar"))
        shipped = {p[4:]: (False, t.encode()) for p, t in self.FILES.items() if p.startswith("gen/")}
        files = {"gen/meta.json": {"name": "gen", "version": "1.0.0", "tree": tree_id(shipped),
                                   "source": {"repo": REPO, "path": "gen", "tag": "gen-v1.0.0", "sha": sha}},
                 "names.json": ["gen", *new], "new.json": list(new)}
        for rel, data in files.items():
            with open(os.path.join(built, rel), "w", encoding="utf-8") as f:
                json.dump(data, f)
        with open(os.path.join(self.tmp, "bin", "gh"), "w", encoding="utf-8") as f:
            f.write("#!/usr/bin/env bash\n[[ $1 == attestation && -z ${FAKE_UNATTESTED:-} ]]\n")
        os.chmod(os.path.join(self.tmp, "bin", "gh"), 0o755)
        pushed = os.path.join(self.tmp, "manifest.json")
        p = subprocess.run([os.path.join(self.root, "release", "verify-published"), built], capture_output=True, text=True,
                           env=dict(self.env, FAKE_TAGGED=tagged, FAKE_PUSHED=pushed, FAKE_UNATTESTED="" if attested else "1",
                                    ATTESTED_DELAY_SCALE="0"), cwd=self.root, check=False)
        self.assertFalse(os.path.exists(pushed))
        return p.returncode, p.stdout + p.stderr

    def test_tagged_versions_are_checked_as_by_the_sign_job(self):
        sha = self.commit()
        shipped = {p[4:]: t for p, t in self.FILES.items() if p.startswith("gen/")}
        tar = dict(shipped, LICENSE=self.FILES["LICENSE"])
        # recipes/demo is in the sign matrix: its empty directory would fail release/sign.
        rc, log = self.verify(sha, tar, new=["recipes/demo"])
        self.assertEqual(rc, 0, log)
        self.assertEqual(log, "gen 1.0.0: published as sha256:tagged\n")
        # No untagged version: the sign matrix is empty and gen still fails on each of the sign job's findings.
        for kwargs, message in (({"tar": shipped}, "PUB-1: gen 1.0.0: tar tree"),  # without the root LICENSE (PUB-15)
                                ({"attested": False}, "PUB-2: ghcr.io/kadet-hub/gen:1.0.0 points to sha256:tagged without"),
                                ({"tagged": ""}, "PUB-16: ghcr.io/kadet-hub/gen:1.0.0 is not tagged, though the build job found it")):
            with self.subTest(message=message):
                rc, log = self.verify(sha, **dict({"tar": tar}, **kwargs))
                self.assertNotEqual(rc, 0, log)
                self.assertIn(message, log)

    def test_index_waits_for_the_verify_job(self):
        # A failed sign job holds back only its own entry; a cancelled one stops the index (PUB-16).
        with open(os.path.join(ROOT, ".github", "workflows", "release.yml"), encoding="utf-8") as f:
            workflow = f.read()
        for line in ("if: needs.build.outputs.new != '[]'", "name: ${{ fromJSON(needs.build.outputs.new) }}",
                     "run: release/verify-published built", "needs: [build, sign, verify]",
                     "needs.verify.result == 'success' && needs.sign.result != 'cancelled'"):
            self.assertIn(line, workflow)


class Mirror(unittest.TestCase):
    """PUB-13: release/mirror-image with a fake oras; FAKE_TAGS lists the mirror's tags as <tag> <digest>."""

    UP = "sha256:" + "u" * 64

    def mirror(self, labels, tags="", created="2026-10-13T21:58:13Z"):
        with tempfile.TemporaryDirectory() as tmp:
            calls, summary = os.path.join(tmp, "calls"), os.path.join(tmp, "summary")
            with open(os.path.join(tmp, "config.json"), "w", encoding="utf-8") as f:
                json.dump({"created": created, "config": {"Labels": labels}}, f)
            with open(os.path.join(tmp, "oras"), "w", encoding="utf-8") as f:
                f.write(f"""#!/usr/bin/env bash
echo "$*" >>{calls!r}
case "$1" in
  resolve) [[ $3 == quay.io/* ]] && {{ echo {self.UP}; exit; }}
           d=$(awk -v t="${{3##*:}}" '$1 == t {{print $2}}' <<<"$FAKE_TAGS"); [[ -n $d ]] || {{ echo "$3: not found" >&2; exit 1; }}; echo "$d" ;;
  manifest) cat {os.path.join(tmp, "config.json")!r} ;;
esac
""")
            os.chmod(os.path.join(tmp, "oras"), 0o755)
            p = subprocess.run([os.path.join(ROOT, "release", "mirror-image"), "quay.io/kubevirt/kubevirt-csi-driver:latest",
                                "kubevirt-csi-driver", "https://github.com/kubevirt/csi-driver", "https://srpm/a/", "https://srpm/b/"],
                               capture_output=True, text=True,
                               env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], REGISTRY="ghcr.io/kadet-hub",
                                        FAKE_TAGS=tags, GITHUB_STEP_SUMMARY=summary), check=False)
            with open(calls, encoding="utf-8") as f:
                writes = [c.split()[0] for c in f.read().splitlines() if c.split()[0] in ("cp", "tag")]
            summary_text = ""
            if os.path.exists(summary):
                with open(summary, encoding="utf-8") as f:
                    summary_text = f.read()
            return p.returncode, p.stdout, writes, summary_text

    def test_new_commit_is_copied_and_tagged(self):
        rc, out, writes, summary = self.mirror({"multi.GIT_SHA": "3a1a099"})
        self.assertEqual((rc, writes), (0, ["cp", "tag"]))
        self.assertIn(f"ghcr.io/kadet-hub/mirror/kubevirt-csi-driver:3a1a099: pushed {self.UP}", out)
        self.assertIn(f"| `{self.UP}` | `ghcr.io/kadet-hub/mirror/kubevirt-csi-driver:3a1a099` |", summary)
        self.assertIn("Source: https://github.com/kubevirt/csi-driver/tree/3a1a099.", summary)
        self.assertIn("Base image source RPMs: https://srpm/a/ https://srpm/b/", summary)

    def test_summary_names_no_commit_for_a_date_tag(self):
        summary = self.mirror({})[3]
        self.assertIn("Source: https://github.com/kubevirt/csi-driver (tag 20261013 is the image date, not a commit).", summary)
        self.assertNotIn("/tree/", summary)

    def test_oci_revision_wins_and_date_is_the_fallback(self):
        self.assertIn(":abc: pushed", self.mirror({"org.opencontainers.image.revision": "abc", "multi.GIT_SHA": "def"})[1])
        self.assertIn(":20261013: pushed", self.mirror({})[1])
        self.assertIn(":20261013: pushed", self.mirror(None)[1])

    def test_existing_tag_is_never_moved(self):
        rc, out, writes, _ = self.mirror({"multi.GIT_SHA": "3a1a099"}, tags=f"3a1a099 {self.UP}")
        self.assertEqual((rc, writes), (0, []))
        self.assertIn("already", out)
        self.assertIn("Source: https://github.com/kubevirt/csi-driver/tree/3a1a099.", self.mirror({"multi.GIT_SHA": "3a1a099"}, tags=f"3a1a099 {self.UP}")[3])
        rc, out, writes, summary = self.mirror({"multi.GIT_SHA": "3a1a099"}, tags="3a1a099 sha256:" + "o" * 64)
        self.assertEqual((rc, writes, summary), (1, [], ""))
        self.assertIn("tag not moved", out)


class PublishSandbox(unittest.TestCase):
    """PUB-14: release/publish-sandbox writes the SBOM of the layout it pushed, with fake docker, skopeo, oras and syft."""

    DIGEST = "sha256:" + "d" * 64

    def test_sbom_of_the_pushed_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            calls, output = os.path.join(tmp, "calls"), os.path.join(tmp, "output")
            fakes = {
                "docker": "exit 0",
                "skopeo": f'd=${{4#oci:}}; d=${{d%:image}}; mkdir -p "$d"; echo \'{{"manifests": [{{"digest": "{self.DIGEST}"}}]}}\' >"$d/index.json"',
                "oras": '[[ $1 == resolve ]] && { echo "$3: not found" >&2; exit 1; }; exit 0',
                "syft": 'for a; do case $a in spdx-json=*) echo "{}" >"${a#spdx-json=}" ;; esac; done',
            }
            for name, body in fakes.items():
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    f.write(f'#!/usr/bin/env bash\necho "{name} $*" >>{calls!r}\n{body}\n')
                os.chmod(os.path.join(tmp, name), 0o755)
            p = subprocess.run([os.path.join(ROOT, "release", "publish-sandbox")], capture_output=True, text=True,
                               env=dict(os.environ, PATH=tmp + os.pathsep + os.environ["PATH"], REGISTRY="ghcr.io/kadet-hub",
                                        GITHUB_OUTPUT=output, RUNNER_TEMP=tmp), check=False)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            with open(output, encoding="utf-8") as f:
                out = dict(line.split("=", 1) for line in f.read().splitlines())
            with open(calls, encoding="utf-8") as f:
                syft = [c for c in f.read().splitlines() if c.startswith("syft ")]
        self.assertEqual((out["publish"], out["digest"], out["sbom"]), ("true", self.DIGEST, os.path.join(tmp, "sandbox.spdx.json")))
        self.assertEqual(len(syft), 1)
        self.assertRegex(syft[0], r"^syft scan -q oci-dir:\S+/layout --source-name ghcr.io/kadet-hub/sandbox --source-version [0-9a-f]{40} ")

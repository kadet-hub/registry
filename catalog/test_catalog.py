import contextlib
import copy
import glob
import gzip
import hashlib
import importlib.util
import io
import itertools
import json
import os
import posixpath
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import unittest
import unittest.mock
import urllib.parse
import xml.etree.ElementTree as ET
import zlib
from datetime import UTC, datetime
from html import unescape as _unescape
from typing import ClassVar

HERE = os.path.dirname(os.path.abspath(__file__))
SEO_CHECK = os.path.join(HERE, "seo_check.py")
sys.path.insert(0, HERE)
import seo_check
from view import (
    README_MAX,
    added_dates,
    git_dates,
    grade,
    readme,
    registry_page,
    releases,
    schema_kinds,
    schema_sources,
    security,
    view,
)

OWNER = "kadet-hub"


WARNING = '<svg class="icon" aria-hidden="true"><use href="#i-warning"/></svg>'  # CAT-59c


def code(html):
    """The text of a code panel: its lines and words are spans (CAT-9g) and a digest's middle is one (CAT-64)."""
    return _unescape(re.sub(r"<[^>]+>", "", html))


SITE = os.path.join(HERE, "site")
PARTIALS = os.path.join(SITE, "layouts", "_partials")
RUN = os.path.join(SITE, "assets", "harbour", "run")
SCENE = ("harbour-wide.html", "harbour-narrow.html", "harbour-crop.html", "spot.html")  # what catalog/harbour_scene.py writes
# Classes the generator gives every part of a kind, for the motion rules of those that move; these parts take no rule of their own.
HOOKS = {"sc", "h-arm", "h-gantry", "h-n-gantry", "h-trolley", "h-tc", "h-n-tca-1", "h-n-tca-2", "h-n-tcb-1", "h-n-tcb-2", "h-glow-1", "h-puff-1",
         "h-smoke-1", "h-tick-1"}
SPOTS = ("catalog", "generator", "recipe", "barge", "basin", "guide", "mast", "pilot", "bollard", "gauge")  # "Page types"
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as f:
        return f.read()


def panel_text(code):
    """CAT-66: the lines of a panel's <code> as the recording has them: tags dropped, so a shortened digest is whole again,
    and a command folded at its flags joined; a fold is ("fold", the lines it leaves out)."""
    rows = []
    for cls, body in re.findall(r'<span class="(ln[^"]*|fold)">(.*?)</span>(?=<span class="(?:ln|fold)|$)', code, re.DOTALL):
        text = _unescape(re.sub(r"<[^>]+>", "", body))
        if cls == "fold":
            rows.append(("fold", sum(int(n) for n in re.findall(r"(\d+) lines?", text))))
        elif rows and isinstance(rows[-1], str) and rows[-1].endswith(" \\"):
            rows[-1] = rows[-1][:-2] + " " + text.lstrip(" ")
        else:
            rows.append(text)
    return rows


def panels(html):
    """Every code panel of the figure and the live edit: its title, or the path above it, and its <code>."""
    return re.findall(r'<p class="(?:term-title|path)">([^<]+)</p>\s*<pre><code>(.*?)</code></pre>', html, re.DOTALL)


def spot(name):
    return re.search(rf'eq \. "{name}" \}}\}}(<svg.*?</svg>)', read(PARTIALS, "spot.html"), re.DOTALL).group(1)



# CAT-59: the token tables of "Visual identity" in docs/specs/catalog-visual-identity.md, light and dark.
TOKENS = {
    "bg": ("#f4f5fb", "#1c1b3a"), "bg-subtle": ("#e9ebfa", "#232249"), "surface": ("#ffffff", "#2a2952"), "text": ("#1c1b3a", "#e3e4fd"),
    "text-muted": ("#48476b", "#b9bdf6"), "accent": ("#3b3fc4", "#a5a8fa"), "accent-strong": ("#1c1b3a", "#e3e4fd"), "accent-bg": ("#e3e4fd", "#2e2f6b"),
    "on-accent": ("#ffffff", "#1c1b3a"), "teal": ("#18a999", "#18a999"), "on-teal": ("#07211d", "#07211d"), "teal-bg": ("#b9efe6", "#0e4d45"),
    "teal-line": ("#118a7b", "#2ec4b3"), "signal": ("#e26a1f", "#e26a1f"), "on-signal": ("#1c1b3a", "#1c1b3a"), "signal-text": ("#7a3208", "#ff8a3d"),
    "signal-bg": ("#ffe3cf", "#3a2418"), "focus": ("#bc5718", "#ff8a3d"), "border": ("#dfe0f2", "#3a3970"), "border-strong": ("#787dc1", "#8286cc"),
    "warn": ("#9a3412", "#fdba74"), "warn-bg": ("#fff1e7", "#3a2112"), "ok": ("#166534", "#86efac"), "ok-bg": ("#e8f7ee", "#12301e"),
    "sc-water": ("#cdd5fb", "#232262"), "sc-shallow": ("#dbe1fd", "#2b2a72"), "sc-shade": ("#d9defb", "#b4b3e6"),
    "sc-shade-road": ("#cbcff4", "#25245f"), "sc-shade-water": ("#b7c1f6", "#1b1a52"), "sc-shade-deck": ("#b2b5f4", "#b2b5f4"),
    "sc-land-t": ("#ffffff", "#3a3984"), "sc-land-r": ("#b9bdf6", "#302f70"), "sc-land-l": ("#9ea3f2", "#282763"), "sc-road": ("#dfe1f7", "#2e2d6c"),
    "sc-foam": ("#ffffff", "#5655a8"), "sc-light": ("#ffffff", "#ffffff"), "sc-wht-r": ("#e9eafd", "#e9eafd"), "sc-wht-l": ("#cfd2fb", "#cfd2fb"),
    "sc-ink": ("#1c1b3a", "#1c1b3a"), "sc-ind-t": ("#e3e4fd", "#e3e4fd"), "sc-ind-r": ("#a5a8fa", "#a5a8fa"), "sc-ind-l": ("#8a8ef7", "#8a8ef7"),
    "sc-kub-t": ("#b0b4ff", "#b0b4ff"), "sc-kub-r": ("#5b61ea", "#5b61ea"), "sc-kub-l": ("#454acf", "#454acf"),
    "sc-hull-t": ("#c7c9fb", "#c7c9fb"), "sc-hull-r": ("#4347c4", "#4347c4"), "sc-hull-l": ("#34379f", "#34379f"),
    "sc-teal-t": ("#b9efe6", "#b9efe6"), "sc-teal-r": ("#18a999", "#18a999"), "sc-teal-l": ("#118a7b", "#118a7b"),
    "sc-or-t": ("#ffd2b3", "#ffd2b3"), "sc-or-r": ("#ff8a3d", "#ff8a3d"), "sc-or-l": ("#e26a1f", "#e26a1f"),
}
# CAT-59a: the CSS named colours besides transparent and currentColor.
NAMED_COLOURS = {
    "aliceblue", "antiquewhite", "aqua", "aquamarine", "azure", "beige", "bisque", "black", "blanchedalmond", "blue", "blueviolet", "brown",
    "burlywood", "cadetblue", "chartreuse", "chocolate", "coral", "cornflowerblue", "cornsilk", "crimson", "cyan", "darkblue", "darkcyan",
    "darkgoldenrod", "darkgray", "darkgreen", "darkgrey", "darkkhaki", "darkmagenta", "darkolivegreen", "darkorange", "darkorchid", "darkred",
    "darksalmon", "darkseagreen", "darkslateblue", "darkslategray", "darkslategrey", "darkturquoise", "darkviolet", "deeppink", "deepskyblue",
    "dimgray", "dimgrey", "dodgerblue", "firebrick", "floralwhite", "forestgreen", "fuchsia", "gainsboro", "ghostwhite", "gold", "goldenrod",
    "gray", "green", "greenyellow", "grey", "honeydew", "hotpink", "indianred", "indigo", "ivory", "khaki", "lavender", "lavenderblush",
    "lawngreen", "lemonchiffon", "lightblue", "lightcoral", "lightcyan", "lightgoldenrodyellow", "lightgray", "lightgreen", "lightgrey",
    "lightpink", "lightsalmon", "lightseagreen", "lightskyblue", "lightslategray", "lightslategrey", "lightsteelblue", "lightyellow", "lime",
    "limegreen", "linen", "magenta", "maroon", "mediumaquamarine", "mediumblue", "mediumorchid", "mediumpurple", "mediumseagreen",
    "mediumslateblue", "mediumspringgreen", "mediumturquoise", "mediumvioletred", "midnightblue", "mintcream", "mistyrose", "moccasin",
    "navajowhite", "navy", "oldlace", "olive", "olivedrab", "orange", "orangered", "orchid", "palegoldenrod", "palegreen", "paleturquoise",
    "palevioletred", "papayawhip", "peachpuff", "peru", "pink", "plum", "powderblue", "purple", "rebeccapurple", "red", "rosybrown",
    "royalblue", "saddlebrown", "salmon", "sandybrown", "seagreen", "seashell", "sienna", "silver", "skyblue", "slateblue", "slategray",
    "slategrey", "snow", "springgreen", "steelblue", "tan", "teal", "thistle", "tomato", "turquoise", "violet", "wheat", "white", "whitesmoke",
    "yellow", "yellowgreen",
}


def digests_shown(test, out):
    """CAT-64, CAT-64a: in every code panel the site writes, a sha256 digest shows its first and last eight characters and keeps all 64
    in its text and its title, and its page shows it whole once, in two halves of 32. Returns how many digests were checked."""
    short = r'<span class="dg" title="sha256:([0-9a-f]{64})">sha256:[0-9a-f]{8}<span class="dg-e"></span><span class="dg-m">[0-9a-f]{48}</span>[0-9a-f]{8}</span>'
    count = 0
    for path in glob.glob(os.path.join(out, "**", "index.html"), recursive=True):
        html = read(path)
        figure = "".join(re.findall(r'<section class="(?:harbour|live-edit)[^"]*".*?</section>', html, re.DOTALL))  # the figure and the live edit
        for panel in re.findall(r'<pre id="[^"]+"><code>(.*?)</code></pre>', html, re.DOTALL) + re.findall(r"<pre><code>(.*?)</code></pre>", figure, re.DOTALL):
            test.assertNotRegex(re.sub(short, "", panel), DIGEST, path)  # no digest at its whole length
            for h in re.findall(short, panel):
                test.assertIn(f"sha256:{h}", code(panel), path)
                test.assertEqual(html.count(f'<code class="digest sha"><span>sha256:{h[:32]}</span><span>{h[32:]}</span></code>'), 1, (path, h))
                count += 1
    return count


def warnings_open_with_the_icon(test, out):
    """CAT-59c: every warning on every page of the build opens with the warning icon, hidden ones too."""
    count = 0
    for path in glob.glob(os.path.join(out, "**", "index.html"), recursive=True):
        for warning in re.findall(r'class="warning"[^>]*>(.{0,80})', read(path)):
            test.assertTrue(warning.startswith(WARNING), (path, warning))
            count += 1
    return count


def contrast(a, b):
    """WCAG contrast ratio of two #rrggbb colours (CAT-54, PG-25)."""
    def luminance(hex_colour):
        rgb = [int(hex_colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        r, g, b = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def png_rows(path):
    """CAT-58: width, height, bytes per pixel and the unfiltered rows of an 8-bit RGB or RGBA PNG without interlacing."""
    with open(path, "rb") as f:
        data = f.read()
    pos, idat = 8, b""
    while pos < len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        if kind == b"IHDR":
            width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", data[pos + 8:pos + 21])
            if (depth, colour in (2, 6), interlace) != (8, True, 0):
                raise ValueError(f"{path}: depth {depth}, colour type {colour}, interlace {interlace}")
        elif kind == b"IDAT":
            idat += data[pos + 8:pos + 8 + length]
        pos += 12 + length
    bpp = 3 if colour == 2 else 4
    raw, stride, prev, rows = zlib.decompress(idat), width * bpp, bytearray(width * bpp), []
    for y in range(height):  # PNG filter types 1 to 4: Sub, Up, Average, Paeth
        kind, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1:(y + 1) * (stride + 1)])
        for i in range(stride) if kind else ():
            a = line[i - bpp] if i >= bpp else 0
            if kind == 1:
                line[i] = (line[i] + a) & 255
            elif kind == 2:
                line[i] = (line[i] + prev[i]) & 255
            elif kind == 3:
                line[i] = (line[i] + (a + prev[i]) // 2) & 255
            else:
                b, c = prev[i], prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                line[i] = (line[i] + (a if abs(p - a) <= min(abs(p - b), abs(p - c)) else b if abs(p - b) <= abs(p - c) else c)) & 255
        rows.append(bytes(line))
        prev = line
    return width, height, bpp, rows


def record(d, yanked=None, description="Renders a ConfigMap", tags=("helm",), advisories=()):
    return {"digest": "sha256:" + d * 64, "yanked": yanked, "advisories": list(advisories), "published": "2026-10-09T05:34:57Z",
            "description": description, "tags": list(tags), "license": "Apache-2.0", "kapitan": ">=0.36.3,<0.37",
            "krab": None, "tree": "0" * 40, "owners": [331675722], "binaries": [], "output_capabilities": [],
            "unparsed_outputs": [], "charts": [],
            "source": {"repo": "https://github.com/example/demo.git", "path": ".", "tag": "v1.0.0", "sha": "c" * 40}}


COMPAT = [{"software": "External Secrets Operator", "version": "2.11.0", "source": "https://github.com/external-secrets/external-secrets/tree/v2.11.0/config/crds/bases"},
          {"software": "External Secrets Operator", "version": "2.11.0", "source": "https://github.com/external-secrets/external-secrets/tree/v2.11.0/config/crds/other"}]

SCAN = {"at": "2026-10-10T08:00:00Z", "gate": "d" * 40, "run": "https://github.com/kadet-hub/registry/actions/runs/42",
        "exceptions": 1, "checks": [{"id": "secrets", "tool": "gitleaks 8.30.1"}, {"id": "sandbox", "tool": "gVisor 20261005, Kapitan 0.36.3"}]}

# CAT-27: 200 lines with markup and control characters.
DIFF = ("--- a/compiled/t/cm.yml\n+++ b/compiled/t/cm.yml\n@@ -1 +1,196 @@\n-<script>alert(4)</script>\n"
        + "".join(f"+line {i}\x1b[31m\u202e\r\n" for i in range(196)))
OUTPUT_DIFF = {"base": "1.2.0", "files": 1, "hunks": 1, "sha256": hashlib.sha256(DIFF.encode()).hexdigest()}

# PUB-10: the kinds record of demo 1.10.0, with entries view.py drops (CAT-29).
KINDS = [{"group": "gateway.networking.k8s.io", "version": "v1", "kind": "HTTPRoute"}, {"group": "", "version": "v1", "kind": "ConfigMap"},
         {"group": "<b>", "version": "v1", "kind": "X"}, {"group": "", "version": "v1", "kind": "Bad Kind"},
         {"group": "", "version": "1", "kind": "Y"}, {"group": "", "version": "v1"}, "ConfigMap"]

INDEX = {"serial": 7, "generators": {
    "demo": {"1.0.0": record("a", yanked="broken", advisories=["GHSA-2345-6789-cfgh"]),
             "1.10.0": dict(record("b", description="<script>alert(1)</script>"), scan=SCAN, compatibility=COMPAT, output_diff=OUTPUT_DIFF,
                           kinds=KINDS, backends=["reclass-rs", "omegaconf"], krab="compatible"),
             "1.2.0": record("c")},
    "old": {"0.1.0": record("d", yanked="entry removed", tags=())},
}}
# Site only: a listed generator without scan record or compatibility, its description with line breaks and control characters.
PLAIN = "Renders a [ConfigMap](x)\r\n## Not a heading\t\x9b31m\u202e*bold*"  # characters XML allows: the feed lists it
SITE_INDEX = {**INDEX, "generators": {**INDEX["generators"], "plain": {"0.2.0": dict(record("e", tags=(), description=PLAIN), published="2026-09-30T23:59:59Z",
                                                                                    output_diff={"base": None, "error": "no earlier listed version"})}}}

# CAT-31: open requests as the build writes them, with a body view.py drops and an entry it rejects.
WANTED = [{"number": 7, "title": "[request] <script>alert(5)</script>\x1b[31m\u202e  cert-manager", "up": 2, "created": "2026-10-03T09:00:00Z",
           "updated": "2026-10-12T10:00:00Z", "body": "<b>body text</b>"},
          {"number": 9, "title": "[request] loki", "up": 5, "created": "2026-10-05T09:00:00Z", "updated": "2026-10-06T10:00:00Z"},
          {"number": 4, "title": "[request] keycloak", "up": 2, "created": "2026-10-01T09:00:00Z", "updated": "2026-10-01T09:00:00Z"},
          {"number": "8", "title": "not a number", "up": 1, "created": "2026-10-01T09:00:00Z", "updated": "2026-10-01T09:00:00Z"}]
# CAT-41: open recipe requests of kadet-hub/recipes, in the same form.
WANTED_RECIPES = [{"number": 3, "title": "[request] Immich <b>x</b>", "up": 1, "created": "2026-11-01T09:00:00Z", "updated": "2026-11-02T10:00:00Z"},
                  {"number": 5, "title": "[request] Paperless-ngx", "up": 4, "created": "2026-11-03T09:00:00Z", "updated": "2026-11-03T09:00:00Z"}]



def gate_comment(verdict, kind, report):
    """CAT-33: a version of the gate comment as the comment job writes it (REV-2)."""
    head = {"new": [f"New entry; source tree: https://github.com/example/demo/tree/{'c' * 40}", ""],
            "update": [f"Code diff since the approved version: https://github.com/example/demo/compare/{'a' * 40}...{'c' * 40}", ""]}
    return "\n".join(["<!-- kadet-hub-gate -->", f"**gate: {verdict}** ([run](https://github.com/{OWNER}/registry/actions/runs/1))", ""]
                     + head.get(kind, []) + ["````", report, "````"])


# CAT-33: lines of the finding form the gate prints when the checks pass.
PASSING = ("## Registration\n## Sandbox compile\n### backend reclass-rs\nQA-6: tag kubernetes: compiled/t/cm.yml\nreview: REG-3: demo is one edit away from deno\n"
           "QA-7: validated against Calico 3.33.0\nQA-10: validated against kube-apiserver v1.37.1: 1 built-in documents, 0 skipped\n"
           "SEC-12: declared admission: a ValidatingWebhookConfiguration\n### krab\nCMP-4: krab compatible\n## Output diff\n"
           "SEC-13: output diff against the approved version: 1 files, 1 hunks")
# CAT-33: pull requests as the build writes them, with comments and pull requests view.py does not count.
GATE = [
    {"number": 1, "files": ["generators/demo.yaml"], "comments": [{"author": "github-actions", "versions": [
        gate_comment("passed", "new", PASSING),
        gate_comment("failed", "new", "## Static checks\nguarddog: threat-filesystem-destruction: 1\n" + PASSING),
        gate_comment("failed", None, "REG-1: tag v1.0.0 resolves to nothing, entry pins " + "c" * 40)]}]},
    {"number": 2, "files": ["generators/demo.yaml"], "comments": [
        {"author": "renovate", "versions": ["looks good"]},
        {"author": "github-actions", "versions": [gate_comment("failed", "update", (
            "REG-1: tag v1.1.0 resolves to nothing, entry pins " + "c" * 40 + "\nSEC-3: <script>alert(6)</script>\nXSS-1: no gate requirement\n"
            "QA-6: tag helm: no chart in the manifest and no helm template in binaries\nQA-10: compiled/t/d.yml: Deployment d: unknown field\n"
            + PASSING.replace("CMP-4", "CMP-5: output differs with --cache on omegaconf:\nCMP-4")
            + "\nSEC-13: the approved version's compile reported, not judged:\nQA-11: compiled/t/x.yml: X x: rejected"))]}]},
    {"number": 3, "files": ["generators/old.yaml"], "comments": [{"author": "github-actions", "versions": [
        gate_comment("failed", None, "## Registration\nREG-9: removing old must add it to policy/reserved-names.txt")]}]},
    {"number": 4, "files": ["catalog/view.py", "generators/README.md"], "comments": [{"author": "github-actions", "versions": [
        gate_comment("failed", None, "GI-2: one entry per pull request")]}]},
    {"number": 5, "files": ["generators/evil.yaml"], "comments": [{"author": "mallory", "versions": [gate_comment("failed", "new", "SEC-9: forged")]}]},
    {"number": 6, "files": ["generators/plain.yaml"], "comments": [{"author": "github-actions", "versions": [
        gate_comment("passed", "update", PASSING), "<!-- kadet-hub-gate --> no newline"]}]},
    {"number": 7, "files": ["generators/plain.yaml"], "comments": []},
    "x", {"number": 8}, {"number": 9, "files": "generators/a.yaml", "comments": "x"},
]


README = """# Demo

Intro with <script>alert(2)</script> raw HTML and <b>bold</b>.

[docs](docs/usage.md) [site](https://example.org/x) [bad](javascript:alert(3)) [anchor](#usage)
[proto](//evil.example/x)

![diagram](img/arch.png)

## Usage

#### Skipped level

```yaml
parameters:
  demo: {}
```

| a | b |
|---|---|
| 1 | 2 |

{{< nonexistent >}} {{% nonexistent %}} {{< diagram name="x" >}}

`{{< inline >}}`
"""


# CAT-29: SBOM file names; only schemas/<group>/<kind>_<version>.json count.
SBOM_FILES = ["./README.md", "./schemas/sources.yaml", "./schemas/gateway.networking.k8s.io/httproute_v1.json",
              "./schemas/gateway.networking.k8s.io/httproute_v1beta1.json", "./schemas/core/configmap_v1.json",
              "./schemas/gateway.networking.k8s.io/crds/httproutes.yaml", "./schemas/terraform/hashicorp_aws_6.68.0.json",
              "./schemas/terraform/x_v1.json", "./schemas/<script>/x_v1.json", "./schemas/../evil_v1.json",
              "./schemas/apps/Deployment_v1.json", "./lib/schemas/apps/deployment_v1.json"]


def sbom(path, names):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"spdxVersion": "SPDX-2.3", "files": [{"fileName": n} for n in names]}, f)


def artifact(path, files):
    with tarfile.open(path, "w") as t:
        for name, text in files.items():
            data = text.encode()
            info = tarfile.TarInfo(name)
            info.size = len(data)
            t.addfile(info, __import__("io").BytesIO(data))


def sources_layers(tmp, layers):
    """CAT-29c: <tmp>/artifacts/<name>.tar whose schemas/sources.yaml maps each key to its software, in the QA-7 form."""
    path = os.path.join(tmp, "artifacts")
    os.makedirs(path)
    for name, entries in layers.items():
        artifact(os.path.join(path, f"{name}.tar"), {"./schemas/sources.yaml": "# QA-7\n" + "".join(
            f"{key}:\n  software: {software}\n  version: 1.0.0\n  copyright:\n    - x\n" for key, software in entries.items())})
    return path


# CAT-37c: a kadet-hub/recipes recipe as fetched to inventory/classes/recipes/<name>/, raw HTML in a section.
CHART_RECIPE_SHA = "1" * 40
CHART_RECIPE_FILES = {
    "README.md": "# cert-manager\n\nThe controller and the webhook, rendered by the kadet-hub `kubernetes`\ngenerator. Derived from the chart:\n\n"
                 f"Source: `oci://quay.io/jetstack/charts/cert-manager:v1.21.2@sha256:{'c' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.cert-manager\n  - recipes.cert-manager.crds   # the chart's crds.enabled\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n## Settings\n\n| Chart value | Inventory |\n|---|---|\n| `replicaCount` | `components.cert-manager.replicas` |\n\n"
                 "## Left out {#startupapicheck-hook}\n\nThe hook <script>alert(8)</script> `Job/cert-manager-startupapicheck`.\n\n"
                 "## Renamed RBAC objects\n\n| Chart | Recipe |\n|---|---|\n| `cert-manager:leaderelection` | `cert-manager-leaderelection` |\n\n"
                 "## Proof\n\n`check cert-manager --level deploys` on kind.\n\n## Replacing a Helm release\n\nNot tested.\n",
    # A leading comment with a comma before any colon, as homepage's kubernetes.yml has: Hugo reads such a string as CSV.
    "init.yml": "# The controller, the webhook\nclasses:\n  - .controller\n  - .webhook\nparameters:\n  kapitan:\n    dependencies:\n      - type: oci\n"
                f"        source: ghcr.io/{OWNER}/kubernetes:1.7.0@sha256:{'d' * 64}\n        output_path: lib/kubernetes\n",
    "controller.yml": "parameters:\n  components:\n    cert-manager:\n      application: cert-manager\n",
    "webhook.yml": "parameters:\n  components:\n    cert-manager-webhook:\n      application: cert-manager\n",
    "crds.yml": "# The chart's CRDs, behind crds.enabled\nparameters:\n  kapitan:\n    compile: []\n",
}
# CAT-37e: a kadet-hub/recipes recipe migrated from a Docker Compose file.
COMPOSE_SOURCE = f"https://github.com/miniflux/v2/blob/{'2' * 40}/contrib/docker-compose/basic.yml"
COMPOSE_RECIPE_FILES = {
    "README.md": "# miniflux\n\nMiniflux and its PostgreSQL database, from the Docker Compose file.\n\n"
                 f"Source: `{COMPOSE_SOURCE}@sha256:{'f' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.miniflux\nparameters:\n  applications:\n    miniflux:\n      admin:\n        password: <ref>\n```\n\n"
                 "## Required parameters\n\nThe password must be set as a ref. Without it the compile stops with\n"
                 "`Interpolation key 'applications.miniflux.admin.password' not found`.\n\n"
                 "## Settings\n\n| Compose | Inventory |\n|---|---|\n| `ADMIN_USERNAME` | `applications.miniflux.admin.username` |\n\n"
                 "## Mapping\n\n| Compose | Recipe |\n|---|---|\n| service `db` | StatefulSet `miniflux-db` |\n\n"
                 "## Proof\n\n`check miniflux --level deploys` on kind.\n",
    "init.yml": "classes:\n  - .miniflux\n  - .db\nparameters:\n  kapitan:\n    dependencies:\n      - type: oci\n"
                f"        source: ghcr.io/{OWNER}/kubernetes:1.7.0@sha256:{'d' * 64}\n        output_path: lib/kubernetes\n",
    "miniflux.yml": "parameters:\n  components:\n    miniflux:\n      application: miniflux\n",
    "db.yml": "parameters:\n  components:\n    miniflux-db:\n      application: miniflux\n",
}

# CAT-38a: valkey, moved from kadet-hub/examples under the same name.
VALKEY_RECIPE_FILES = {
    "README.md": "# valkey\n\nValkey, rendered by the kadet-hub `kubernetes` generator from the valkey-io chart.\n\n"
                 f"Source: `oci://ghcr.io/valkey-io/valkey-helm/valkey:0.12.0@sha256:{'a' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Replaces\n\nThis recipe replaces the `valkey` recipe of kadet-hub/examples. <script>alert(9)</script>\n\n"
                 "| kadet-hub/examples | This recipe |\n|---|---|\n| StatefulSet `valkey` | Deployment `valkey` |\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.valkey\n```\n\n"
                 "## Required parameters\n\n`applications.valkey.password` must be set.\n\n"
                 "## Settings\n\n| Chart value | Inventory |\n|---|---|\n| `valkeyConfig` | `applications.valkey.config` |\n\n"
                 "## Proof\n\n`check valkey --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .valkey\n"),
    "valkey.yml": "parameters:\n  components:\n    valkey:\n      application: valkey\n",
}

# CAT-37f: mysql, designed on its project's image and moved from kadet-hub/examples under the same name.
DESIGN_SOURCE = f"container-registry.oracle.com/mysql/community-server:9.7.4@sha256:{'b' * 64}"
MYSQL_RECIPE_FILES = {
    "README.md": "# mysql\n\nMySQL Community Server as a single instance, designed in kadet-hub on Oracle's image.\n\n"
                 f"Source: `{DESIGN_SOURCE}`\n\nLevel: `deploys`\n\n"
                 "## Replaces\n\nThis recipe replaces the `mysql` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.mysql\n```\n\n"
                 "## Required parameters\n\n`applications.mysql.password` must be set.\n\n"
                 "## Settings\n\n| Setting | Inventory |\n|---|---|\n| MySQL version | `applications.mysql.version` |\n\n"
                 "## Proof\n\n`check mysql --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .mysql\n"),
    "mysql.yml": "parameters:\n  components:\n    mysql:\n      application: mysql\n",
}
MONGODB_RECIPE_FILES = {
    "README.md": "# mongodb\n\nMongoDB Community Server as a single instance, designed in kadet-hub on MongoDB's image.\n\n"
                 f"Source: `docker.io/mongodb/mongodb-community-server:9.0.4-ubi9-slim@sha256:{'e' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Replaces\n\nThis recipe replaces the `mongodb` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.mongodb\n```\n\n"
                 "## Required parameters\n\n`applications.mongodb.password` must be set.\n\n"
                 "## Proof\n\n`check mongodb --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .mongodb\n"),
    "mongodb.yml": "parameters:\n  components:\n    mongodb:\n      application: mongodb\n",
}
# CAT-37f: powerdns, designed on its project's image, a new page beside the examples recipe external-dns-powerdns.
POWERDNS_SOURCE = f"docker.io/powerdns/pdns-auth-51:5.1.5@sha256:{'d' * 64}"
POWERDNS_RECIPE_FILES = {
    "README.md": "# powerdns\n\nPowerDNS Authoritative Server with one zone in SQLite, designed in kadet-hub on PowerDNS's image.\n\n"
                 f"Source: `{POWERDNS_SOURCE}`\n\nLevel: `deploys`\n\n"
                 "## Replaces\n\nThis recipe replaces the PowerDNS part of the `external-dns-powerdns` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.powerdns\n```\n\n"
                 "## Required parameters\n\n`applications.powerdns.api_key` must be set.\n\n"
                 "## Proof\n\n`check powerdns --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .powerdns\n"),
    "powerdns.yml": "parameters:\n  components:\n    powerdns:\n      application: powerdns\n",
}

# CAT-37c: external-dns-powerdns, rebuilt from a chart of an HTTP repository, moved from kadet-hub/examples under the same name.
HTTP_CHART_SOURCE = f"https://kubernetes-sigs.github.io/external-dns/external-dns:1.23.0@sha256:{'6' * 64}"
EXTERNAL_DNS_RECIPE_FILES = {
    "README.md": "# external-dns-powerdns\n\nexternal-dns writing a record for every annotated Service into a zone on PowerDNS. PowerDNS is the included recipe `powerdns`.\n\n"
                 f"Source: `{HTTP_CHART_SOURCE}`\n\nLevel: `deploys`\n\n"
                 "## Replaces\n\nThis recipe replaces the `external-dns-powerdns` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.external-dns-powerdns\n```\n\n"
                 "## Required parameters\n\n`applications.powerdns.api_key` must be set.\n\n"
                 "## Proof\n\n`check external-dns-powerdns --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .external-dns-powerdns\n  - recipes.powerdns\n"),
    "external-dns-powerdns.yml": "parameters:\n  components:\n    external-dns-powerdns:\n      application: external-dns-powerdns\n",
}

# CAT-37f: kafka, designed on Strimzi's image and moved from kadet-hub/examples under the same name, with the prerequisite strimzi.
KAFKA_SOURCE = f"quay.io/strimzi/kafka:1.3.0-kafka-4.3.1@sha256:{'9' * 64}"
KAFKA_RECIPE_FILES = {
    "README.md": "# kafka\n\nApache Kafka as a KRaft cluster, designed in kadet-hub on Strimzi's operator.\n\n"
                 f"Source: `{KAFKA_SOURCE}`\n\nLevel: `deploys`\n\nRequires: `strimzi`\n\n"
                 "## Replaces\n\nThis recipe replaces the `kafka` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.kafka\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check kafka --level deploys` on kind, with `strimzi` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .kafka\n"),
    "kafka.yml": "parameters:\n  components:\n    kafka:\n      application: kafka\n",
}
# CAT-37c: strimzi, the operator kafka requires, rebuilt from Strimzi's chart.
STRIMZI_RECIPE_FILES = {
    "README.md": "# strimzi\n\nThe Strimzi Cluster Operator, rendered by the kadet-hub `kubernetes` generator. Derived from Strimzi's chart:\n\n"
                 f"Source: `oci://quay.io/strimzi-helm/strimzi-kafka-operator:1.3.0@sha256:{'8' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.strimzi\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check strimzi --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .cluster-operator\n"),
    "cluster-operator.yml": "parameters:\n  components:\n    strimzi-cluster-operator:\n      application: strimzi\n",
}
# CAT-37c: postgresql, rebuilt from CloudNativePG's cluster chart and moved from kadet-hub/examples under the same name, with the prerequisite cnpg.
POSTGRESQL_RECIPE_FILES = {
    "README.md": "# postgresql\n\nOne CloudNativePG Cluster, rendered by the kadet-hub `cloudnative-pg` generator from CloudNativePG's chart `cluster`.\n\n"
                 f"Source: `oci://ghcr.io/cloudnative-pg/charts/cluster:0.9.0@sha256:{'4' * 64}`\n\nLevel: `deploys`\n\nRequires: `cnpg`\n\n"
                 "## Replaces\n\nThis recipe replaces the `postgresql` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.postgresql\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check postgresql --level deploys` on kind, with `cnpg` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .cluster\n"),
    "cluster.yml": "parameters:\n  components:\n    postgresql:\n      application: postgresql\n",
}
# CAT-37c: cnpg, the operator postgresql requires, rebuilt from the project's chart.
CNPG_RECIPE_FILES = {
    "README.md": "# cnpg\n\nThe CloudNativePG operator, rendered by the kadet-hub `kubernetes` generator from the project's chart.\n\n"
                 f"Source: `oci://ghcr.io/cloudnative-pg/charts/cloudnative-pg:0.29.1@sha256:{'5' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.cnpg\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check cnpg --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .operator\n"),
    "operator.yml": "parameters:\n  components:\n    cnpg:\n      application: cnpg\n",
}

# CAT-37f: rabbitmq, designed on the official image and moved from kadet-hub/examples under the same name, with the prerequisite rabbitmq-cluster-operator.
RABBITMQ_SOURCE = f"docker.io/library/rabbitmq:4.3.6-management@sha256:{'5' * 64}"
RABBITMQ_RECIPE_FILES = {
    "README.md": "# rabbitmq\n\nRabbitMQ as a cluster of three nodes, designed in kadet-hub on the RabbitMQ Cluster Operator.\n\n"
                 f"Source: `{RABBITMQ_SOURCE}`\n\nLevel: `deploys`\n\nRequires: `rabbitmq-cluster-operator`\n\n"
                 "## Replaces\n\nThis recipe replaces the `rabbitmq` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.rabbitmq\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check rabbitmq --level deploys` on kind, with `cert-manager` and then `rabbitmq-cluster-operator` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .rabbitmq\n"),
    "rabbitmq.yml": "parameters:\n  components:\n    rabbitmq:\n      application: rabbitmq\n",
}
# CAT-37g: rabbitmq-cluster-operator, rebuilt from the project's release manifest, which requires cert-manager.
RABBITMQ_MANIFEST = "https://github.com/rabbitmq/cluster-operator/releases/download/v2.23.1/cluster-operator.yml"
RABBITMQ_OPERATOR_RECIPE_FILES = {
    "README.md": "# rabbitmq-cluster-operator\n\nThe RabbitMQ Cluster Operator, rendered by the kadet-hub `kubernetes` generator from the project's release manifest.\n\n"
                 f"Source: `{RABBITMQ_MANIFEST}@sha256:{'7' * 64}`\n\nLevel: `deploys`\n\nRequires: `cert-manager`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.rabbitmq-cluster-operator\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check rabbitmq-cluster-operator --level deploys` on kind, with `cert-manager` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .operator\n"),
    "operator.yml": "parameters:\n  components:\n    rabbitmq-cluster-operator:\n      application: rabbitmq-cluster-operator\n",
}

# CAT-37c: nextcloud, rebuilt from Nextcloud's chart, with the included recipes postgresql and valkey.
NEXTCLOUD_RECIPE_FILES = {
    "README.md": "# nextcloud\n\nNextcloud, rendered by the kadet-hub `kubernetes` generator from Nextcloud's Helm chart.\n\n"
                 f"Source: `oci://ghcr.io/nextcloud/helm/nextcloud:9.4.1@sha256:{'6' * 64}`\n\nLevel: `deploys`\n\nRequires: `gateway-api`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.nextcloud\n```\n\n"
                 "## Required parameters\n\n`applications.nextcloud.host` must be set.\n\n"
                 "## Proof\n\n`check nextcloud --level deploys` on kind, with `cnpg` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - recipes.postgresql\n  - recipes.valkey\n  - .nextcloud\n"),
    "nextcloud.yml": "parameters:\n  components:\n    nextcloud:\n      application: nextcloud\n",
}

# CAT-37f: keycloak, designed on Keycloak's image and moved from kadet-hub/examples under the same name, with the prerequisites keycloak-operator and cert-manager and the included recipe postgresql.
KEYCLOAK_SOURCE = f"quay.io/keycloak/keycloak:26.8.1@sha256:{'3' * 64}"
KEYCLOAK_RECIPE_FILES = {
    "README.md": "# keycloak\n\nKeycloak as one `Keycloak` resource of the Keycloak Operator, designed in kadet-hub on Keycloak's image.\n\n"
                 f"Source: `{KEYCLOAK_SOURCE}`\n\nLevel: `deploys`\n\nRequires: `keycloak-operator`, `cert-manager`\n\n"
                 "## Replaces\n\nThis recipe replaces the `keycloak` recipe of kadet-hub/examples.\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.keycloak\n```\n\n"
                 "## Required parameters\n\n`applications.keycloak.host` must be set.\n\n"
                 "## Proof\n\n`check keycloak --level deploys` on kind, with `keycloak-operator`, `cert-manager` and, through `postgresql`, `cnpg` installed first.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .keycloak\n  - recipes.postgresql\n"),
    "keycloak.yml": "parameters:\n  components:\n    keycloak:\n      application: keycloak\n",
}
# CAT-37c: keycloak-operator, the operator keycloak requires, rebuilt from the project's chart.
KEYCLOAK_OPERATOR_RECIPE_FILES = {
    "README.md": "# keycloak-operator\n\nThe Keycloak Operator, rendered by the kadet-hub `kubernetes` generator from the project's chart.\n\n"
                 f"Source: `oci://quay.io/keycloak/keycloak-operator-helm:26.8.1@sha256:{'0' * 64}`\n\nLevel: `deploys`\n\n"
                 "## Include\n\n```yaml\nclasses:\n  - recipes.keycloak-operator\n```\n\n"
                 "## Required parameters\n\nNo parameter has to be set.\n\n"
                 "## Proof\n\n`check keycloak-operator --level deploys` on kind.\n",
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace("  - .controller\n  - .webhook\n", "  - .keycloak-operator\n"),
    "keycloak-operator.yml": "parameters:\n  components:\n    keycloak-operator:\n      application: keycloak-operator\n",
}

# CAT-37c, CAT-37e: the other recipes with a content page, as the chart or compose fixture under their own name.
NEW_RECIPES = tuple(
    (name, {k.replace(base, name): v.replace(base, name) for k, v in files.items()})
    for base, files, names in (
        ("cert-manager", CHART_RECIPE_FILES, ("authentik", "blackbox-exporter", "gitea", "immich", "jellyfin", "n8n", "netbox",
                                              "ollama", "open-webui", "semaphore", "mariadb", "wordpress", "forgejo", "memcached",
                                              "ghost", "home-assistant", "homepage", "litellm", "matrix-synapse", "mattermost",
                                              "qdrant", "rocketchat", "stirling-pdf", "zulip", "langfuse", "librechat", "mlflow", "stalwart",
                                              "external-secrets", "defectdojo", "clickhouse", "lens", "fritz-exporter", "smartctl-exporter", "node-exporter",
                                              "headroom", "kube-prometheus-stack-crds", "kube-prometheus-stack", "kube-state-metrics",
                                              "cadvisor", "loki", "alloy", "grafana", "velero")),
        ("miniflux", COMPOSE_RECIPE_FILES, ("paperless-ngx", "pihole", "searxng", "uptime-kuma", "vaultwarden", "umami",
                                            "actual", "ejabberd", "memos", "navidrome", "jitsi-meet", "ntfy", "linkding", "gotify",
                                            "opnsense-exporter", "speaches", "open-archiver", "gitlab")))
    for name in names)


def recipe_classes(root):
    """Writes the classes of every recipe page under root (an assets/classes or inventory/classes directory)."""
    for recipe, files in (("cert-manager", CHART_RECIPE_FILES), ("miniflux", COMPOSE_RECIPE_FILES), ("valkey", VALKEY_RECIPE_FILES),
                          ("mysql", MYSQL_RECIPE_FILES), ("mongodb", MONGODB_RECIPE_FILES), ("powerdns", POWERDNS_RECIPE_FILES),
                          ("external-dns-powerdns", EXTERNAL_DNS_RECIPE_FILES), ("kafka", KAFKA_RECIPE_FILES), ("strimzi", STRIMZI_RECIPE_FILES),
                          ("postgresql", POSTGRESQL_RECIPE_FILES), ("cnpg", CNPG_RECIPE_FILES),
                          ("keycloak", KEYCLOAK_RECIPE_FILES), ("keycloak-operator", KEYCLOAK_OPERATOR_RECIPE_FILES),
                          ("rabbitmq", RABBITMQ_RECIPE_FILES), ("rabbitmq-cluster-operator", RABBITMQ_OPERATOR_RECIPE_FILES),
                          ("nextcloud", NEXTCLOUD_RECIPE_FILES), *NEW_RECIPES):
        os.makedirs(os.path.join(root, "recipes", recipe), exist_ok=True)
        for name, text in files.items():
            with open(os.path.join(root, "recipes", recipe, name), "w", encoding="utf-8") as f:
                f.write(text)
    with open(os.path.join(root, "recipes.sha"), "w", encoding="utf-8") as f:
        f.write(CHART_RECIPE_SHA + "\n")


# CAT-38: recipe records as release/index.py writes them (REC-13), with the renders check of REC-12.
RECIPE_SCAN = dict(SCAN, checks=SCAN["checks"] + [{"id": "lint", "tool": "check 0.11.0"}, {"id": "renders", "tool": "check 0.11.0, kind v0.33.0"}])
RECIPE_SHA = "2" * 40


def recipe_record(name, d, version="1.0.0", yanked=None, generators=(("kubernetes", "1.7.0", "d"),), includes=(), capabilities=(), scan=RECIPE_SCAN):
    return {"digest": "sha256:" + d * 64, "yanked": yanked, "advisories": [], "published": "2026-10-26T15:53:43Z",
            "description": f"The {name} recipe {version}.", "license": "Apache-2.0", "owners": [331675722], "tree": "0" * 40, "level": "deploys",
            "chart": {"repo": "quay.io/jetstack/charts/cert-manager", "version": "v1.22.0", "digest": "sha256:" + "c" * 64},
            "generators": [{"name": n, "version": v, "digest": "sha256:" + x * 64} for n, v, x in generators],
            "includes": [{"name": n, "version": v, "digest": "sha256:" + x * 64} for n, v, x in includes],
            "output_capabilities": list(capabilities), "kinds": [{"group": "cert-manager.io", "version": "v1", "kind": "Certificate"}],
            "scan": scan, "output_diff": {"base": None, "error": "no earlier listed version"},
            "source": {"repo": "https://github.com/kadet-hub/recipes.git", "path": name, "tag": f"{name}-v{version}", "sha": RECIPE_SHA}}


LISTED_INDEX = {"serial": 64, "generators": {
    "kubernetes": {"1.7.0": record("d"), "1.7.1": record("e"), "1.9.0": record("9", yanked="renders a broken Service")}},
    "recipes": {
        "cert-manager": {"1.0.0": recipe_record("cert-manager", "a", yanked="wrong CRDs"),
                         "1.1.0": dict(recipe_record("cert-manager", "b", "1.1.0", generators=(("kubernetes", "1.7.1", "e"),),
                                                     capabilities=("admission-webhook",)), backends=["omegaconf"])},
        "valkey": {"1.0.0": recipe_record("valkey", "3", generators=(("kubernetes", "1.9.0", "9"),))},  # pins a yanked generator
        "external-dns-powerdns": {"1.0.0": recipe_record("external-dns-powerdns", "4", includes=(("powerdns", "1.0.0", "5"),), scan=SCAN)},
        "powerdns": {"1.0.0": {k: v for k, v in recipe_record("powerdns", "5").items() if k != "chart"}},  # designed: no chart
        "mysql": {"1.0.0": recipe_record("mysql", "6", yanked="entry removed")},  # every version yanked
        "no-page": {"1.0.0": recipe_record("no-page", "7")},  # no content page
    }}
# CAT-38: the cert-manager layer of 1.1.0, with another chart and generator pin than main, a relative link and a shortcode.
ARTIFACT_CHART = f"oci://quay.io/jetstack/charts/cert-manager:v1.22.0@sha256:{'c' * 64}"
CERT_MANAGER_LAYER = dict(CHART_RECIPE_FILES, **{
    "README.md": CHART_RECIPE_FILES["README.md"]
        .replace("oci://quay.io/jetstack/charts/cert-manager:v1.21.2", "oci://quay.io/jetstack/charts/cert-manager:v1.22.0")
        .replace("Derived from the chart:", "Derived from the chart {{< nonexistent >}}:")
        .replace("| `replicaCount` |", "| `webhook.timeoutSeconds` | `components.cert-manager-webhook.timeout` |\n| `replicaCount` |")
        .replace("on kind.\n\n## Replacing", "on kind with [the values](tests/values.yaml). {{% nonexistent %}}\n\n## Replacing"),
    "init.yml": CHART_RECIPE_FILES["init.yml"].replace(f"kubernetes:1.7.0@sha256:{'d' * 64}", f"kubernetes:1.7.1@sha256:{'e' * 64}"),
    "vendor/cert-manager.crds.yaml": "# not shown\n"})
LAYERS = {"cert-manager": CERT_MANAGER_LAYER, "valkey": VALKEY_RECIPE_FILES, "external-dns-powerdns": EXTERNAL_DNS_RECIPE_FILES,
          "powerdns": POWERDNS_RECIPE_FILES}
IDENTITY = f"https://github.com/{OWNER}/registry/.github/workflows/release.yml@refs/heads/main"


def recipe_layers(root, layers=LAYERS):
    """CAT-38: <root>/recipes/<name>.tar, each a recipe layer as release/build.py writes it (REC-11)."""
    os.makedirs(os.path.join(root, "recipes"), exist_ok=True)
    for name, files in layers.items():
        artifact(os.path.join(root, "recipes", f"{name}.tar"), files)
    return root


def build(index, tmp, artifacts=None, sboms=None, rekor=None, discussions=None, pages=None, diffs=None, wanted=None, gate=None, recipes=None, capture=False, root=HERE,
          security=None, wanted_recipes=None, playground=None):
    path = os.path.join(tmp, "index.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(index, f)
    out = os.path.join(tmp, "out")
    env = dict(os.environ, OWNER=OWNER, CATALOG_OFFLINE="1", CATALOG_ARTIFACTS=artifacts or os.path.join(tmp, "none"),
               CATALOG_SBOMS=sboms or os.path.join(tmp, "none"), CATALOG_REKOR=rekor or os.path.join(tmp, "none.json"),
               CATALOG_DISCUSSIONS=discussions or os.path.join(tmp, "none.json"),
               CATALOG_PAGES=pages or os.path.join(tmp, "none"), CATALOG_DIFFS=diffs or os.path.join(tmp, "none"),
               CATALOG_WANTED=wanted or os.path.join(tmp, "none.json"), CATALOG_GATE=gate or os.path.join(tmp, "none.json"),
               CATALOG_SECURITY=security or os.path.join(tmp, "none.json"), CATALOG_WANTED_RECIPES=wanted_recipes or os.path.join(tmp, "none.json"))
    if recipes is None:
        recipes = os.path.join(tmp, "recipes")
        recipe_classes(os.path.join(recipes, "inventory", "classes"))
    env["CATALOG_RECIPES"] = recipes
    env.pop("CATALOG_PLAYGROUND", None)
    if playground:
        env["CATALOG_PLAYGROUND"] = playground
    subprocess.run([os.path.join(root, "build"), path, out], env=env, check=True, capture_output=capture, text=capture)
    return out


# CAT-36e: the posts that moved to /guides/; each keeps its old URL as an alias (CAT-36f).
MOVED_POSTS = {"actions-runner-controller-dind", "apiserver-dry-run", "bitnami", "cert-manager-helm-chart-patches", "config-tools", "first-platform",
               "gvisor-ci", "helm-chart-vs-kapitan-inventory", "helm-chart-vs-operator", "kube-prometheus-stack-dashboards",
               "kustomize-delete-resource-helm-chart", "kustomize-json-patch-helm-chart", "kustomize-patch-env-helm-chart",
               "nextcloud-helm-chart-bitnami", "renovate-automerge-required-reviews", "same-app", "verify-oci"}
CONTENT = os.path.join(HERE, "site", "content")
CONNECTIVES = {"a", "an", "the", "on", "in", "for", "with", "to", "of"}  # CAT-11m: left out when a title is matched with a query


def front_matter(path):
    with open(path, encoding="utf-8") as f:
        return f.read().split("\n---\n", 1)[0]


class AnswerFirst(unittest.TestCase):  # CAT-11p
    def test_guides_answer_first(self):
        for name in ("actions-runner-controller-dind", "cert-manager-helm-chart-patches", "kustomize-json-patch-helm-chart"):
            with open(os.path.join(CONTENT, "guides", f"{name}.md"), encoding="utf-8") as f:
                intro = f.read().split("\n---\n", 1)[1].split("\n## ", 1)[0]
            block = re.search(r"^```yaml\n(.*?)^```$", intro, re.MULTILINE | re.DOTALL)
            self.assertIsNotNone(block, name)
            self.assertEqual(intro.index("```"), block.start(), name)
            self.assertTrue(block.group(1).startswith("resources:\n  - helm.yaml\n"), name)
            self.assertNotIn("parameters:", block.group(1), name)


def titles(field="title"):
    """CAT-11j: the hand-written title (or another front matter field) of every page under content/, by its path without .md."""
    found = {}
    for path in sorted(glob.glob(os.path.join(CONTENT, "**", "*.md"), recursive=True)):
        m = re.search(rf'^{field}: "?(.*?)"?$', front_matter(path), re.MULTILINE)
        if m:
            found[os.path.relpath(path, CONTENT)[:-3]] = m.group(1)
    return found


def title_words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def joined(text):
    """CAT-11m: the words of a query or title without connectives, run together."""
    return "".join(w for w in title_words(text) if w not in CONNECTIVES)


def leads(title, query):
    """CAT-11m: the number of the title's words that make up the query, 0 when it does not lead with it."""
    want = joined(query)
    got = ""
    for i, w in enumerate(title_words(title), 1):
        got += "" if w in CONNECTIVES else w
        if len(got) >= len(want):
            return i if got.startswith(want) else 0
    return 0


def compares(title):
    """CAT-11a: the number of words of a comparison's "<A> vs <B>" up to the first colon or comma, 0 for any other title."""
    head = re.split(r"[:,]", title, maxsplit=1)[0]
    return len(title_words(head)) if " vs " in head else 0


def title_queries():
    """CAT-11f: every title the table names, with the queries of the rows that name it; "same guide" or "same post" is the row above."""
    with open(os.path.join(HERE, "..", "docs", "specs", "catalog-titles.md"), encoding="utf-8") as f:
        table = f.read().split("\n- CAT-11f:", 1)[1].split("\n- CAT-", 1)[0]
    found, above = {}, []
    for query, pages in re.findall(r"^ *\| (.+) \| (.+) \|$", table, re.MULTILINE):
        if query == "Query":
            continue
        also = [a for group in re.findall(r"\(also ([^)]*)\)", query) for a in re.findall(r'"([^"]+)"', group)]
        query = re.sub(r"\((also|checked|Google)[^)]*\)", "", query)
        named = re.findall(r'(?:guide|blog post) "([^"]+)"', pages) or (above if re.search(r"\bsame (guide|post)\b", pages) else [])
        for title in named:
            found.setdefault(title, []).extend([q.strip() for q in query.split(",") if q.strip()] + also)
        above = named or above
    return found


def query_rows():
    """CAT-11o: per row of the CAT-11f table its queries and the pages it names, guides and posts by title, recipes by path."""
    with open(os.path.join(HERE, "..", "docs", "specs", "catalog-titles.md"), encoding="utf-8") as f:
        table = f.read().split("\n- CAT-11f:", 1)[1].split("\n- CAT-", 1)[0]
    rows, above = [], ([], [])
    for query, pages in re.findall(r"^ *\| (.+) \| (.+) \|$", table, re.MULTILINE):
        if query == "Query":
            continue
        also = [a for group in re.findall(r"\(also ([^)]*)\)", query) for a in re.findall(r'"([^"]+)"', group)]
        query = re.sub(r"\((also|checked|Google)[^)]*\)", "", query)
        named = re.findall(r'(?:guide|blog post) "([^"]+)"', pages)
        recipes = re.findall(r"`/(recipes/[a-z0-9-]+)/`", pages)
        if not named and re.search(r"\bsame (guide|post)\b", pages):
            named = above[0]
        above = (named or above[0], recipes)
        if "the matching" not in pages:  # "the matching `/recipes/<name>/` page" names no fixed page
            rows.append(([q.strip() for q in query.split(",") if q.strip()] + also, named, recipes))
    return rows

def site_fixture(tmp):
    """The build the Site tests check, in tmp; seo-guard builds it with `python3 catalog/test_catalog.py site <dir>` (CI-6)."""
    arts = os.path.join(tmp, "artifacts")
    os.mkdir(arts)
    artifact(os.path.join(arts, "demo.tar"), {"README.md": README, "kapitan-generator.yaml": "name: demo\n"})
    artifact(os.path.join(arts, "old.tar"), {"README.md": "# Old readme\n"})
    sboms = os.path.join(tmp, "sboms", "demo")
    sbom(os.path.join(sboms, "1.10.0.spdx.json"), SBOM_FILES)
    sbom(os.path.join(tmp, "sboms", "plain", "0.2.0.spdx.json"),  # no kinds record: the SBOM's schemas
         ["./schemas/core/configmap_v1.json", "./schemas/gateway.networking.k8s.io/httproute_v1.json"])
    rekor = os.path.join(tmp, "rekor.json")
    with open(rekor, "w", encoding="utf-8") as f:
        json.dump({"demo": {"1.10.0": "3202022821", "1.0.0": "17", "1.2.0": "not-a-number"}}, f)
    discussions = os.path.join(tmp, "discussions.json")
    with open(discussions, "w", encoding="utf-8") as f:
        json.dump({"demo": {"url": f"https://github.com/{OWNER}/registry/discussions/5", "up": 3},
                   "old": {"url": "https://evil.example/x", "up": 1}}, f)
    pages = os.path.join(tmp, "pages")
    os.mkdir(pages)
    with open(os.path.join(pages, "demo.html"), "w", encoding="utf-8") as f:
        f.write('<span class="h6">Total downloads</span>\n<h3 title="1215">1.2k</h3>')
    diffs = os.path.join(tmp, "diffs", "demo")
    os.makedirs(diffs)
    with open(os.path.join(diffs, "1.10.0.output.diff"), "w", encoding="utf-8", newline="") as f:
        f.write(DIFF)
    wanted = os.path.join(tmp, "wanted.json")
    with open(wanted, "w", encoding="utf-8") as f:
        json.dump(WANTED, f)
    gate = os.path.join(tmp, "gate.json")
    with open(gate, "w", encoding="utf-8") as f:
        json.dump(GATE, f)
    wanted_recipes = os.path.join(tmp, "wanted-recipes.json")
    with open(wanted_recipes, "w", encoding="utf-8") as f:
        json.dump(WANTED_RECIPES, f)
    return build(SITE_INDEX, tmp, arts, os.path.dirname(sboms), rekor, discussions, pages, os.path.dirname(diffs), wanted, gate,
                 wanted_recipes=wanted_recipes)


class Site(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = site_fixture(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts):
        with open(os.path.join(self.out, *parts, "index.html"), encoding="utf-8") as f:
            return f.read()

    def pages(self):
        return [self.page(), self.page("generators", "demo"), self.page("generators", "old")]

    def readme_html(self):
        html = self.page("generators", "demo")
        return html[html.index('class="readme"'):html.index('class="versions"')]

    def test_version_page_shows_pinned_entry_and_verification(self):
        html = self.page("generators", "demo")
        text = code(html)
        self.assertIn(f"source: ghcr.io/{OWNER}/demo:1.10.0@sha256:{'b' * 64}", text)
        self.assertIn(f"gh attestation verify \\\n  oci://ghcr.io/{OWNER}/demo@sha256:{'b' * 64}", text)
        self.assertIn(f"https://github.com/{OWNER}/registry/.github/workflows/release.yml@refs/heads/main", text)
        self.assertLess(html.index(">1.10.0"), html.index(">1.2.0"))

    def test_yanked_version_shows_reason_and_no_entry(self):
        html = self.page("generators", "demo")
        self.assertIn("Yanked: broken", html)
        self.assertIn(f"https://github.com/{OWNER}/registry/security/advisories/GHSA-2345-6789-cfgh", html)
        self.assertIn(f'<code class="digest sha"><span>sha256:{"a" * 32}</span><span>{"a" * 32}</span></code>', html)  # CAT-64a
        self.assertNotIn(f"sha256:{'a' * 64}\n        output_path", html)
        self.assertNotIn('data-name="old"', self.page("generators"))  # CAT-26

    def test_pages_without_image_report_say_not_scanned(self):  # CAT-39, CAT-39c
        self.assertIn("<dt>Image security</dt><dd>Not scanned: no image scan was available when this page was built.</dd>", self.page("generators", "demo"))
        self.assertEqual(os.listdir(os.path.join(self.out, "security")), ["index.html"])  # CAT-39d: the overview, without a report
        self.assertIn('<p class="empty">No image report was available when this site was built.</p>', self.page("security"))

    def test_owner_without_login_shows_the_user_id(self):
        self.assertIn('<p class="card-by">by 331675722</p>', self.page("generators"))

    def test_values_are_escaped(self):
        for html in (self.page("generators"), self.page("generators", "demo")):
            self.assertNotIn("<script>alert", html)
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)

    def test_no_resource_from_another_origin(self):
        for html in self.pages():
            for ref in re.findall(r'<(?:script|link|img)\b[^>]*\b(?:src|href)="([^"]*)"', html):
                if not re.search(r'rel="(canonical|me)"', html[html.rfind("<", 0, html.index(ref)):html.index(ref)]):  # load nothing (CAT-53)
                    self.assertNotRegex(ref, r"^(https?:)?//", ref)
            self.assertNotIn(' style="', html)  # the CSP blocks inline styles

    def test_readme_of_the_latest_version_without_raw_html(self):
        html = self.readme_html()
        self.assertIn("<h2", html)  # README headings sit below the page's h1
        self.assertNotIn("<script", html)
        self.assertIn("<!-- raw HTML omitted -->alert(2)", html)
        self.assertNotIn("<b>", html)
        self.assertNotIn("javascript:", html)
        self.assertNotIn("evil.example", html)
        self.assertIn(f'href="https://github.com/example/demo/blob/{"c" * 40}/docs/usage.md"', html)
        self.assertIn('href="https://example.org/x" rel="nofollow noopener"', html)
        self.assertIn('href="#readme-usage"', html)
        self.assertIn('id="readme-usage"', html)
        self.assertNotIn("<img", html)
        self.assertIn(f'href="https://github.com/example/demo/blob/{"c" * 40}/img/arch.png"', html)
        self.assertIn('class="chroma"', html)
        self.assertIn("<p>{{&lt; nonexistent &gt;}} {{% nonexistent %}} {{&lt; diagram name=&ldquo;x&rdquo; &gt;}}</p>", html)  # no shortcode call
        self.assertIn("<code>{{\\&lt; inline &gt;}}</code>", html)  # the escape shows in code
        self.assertNotIn("Old readme", self.page("generators", "old"))  # every version yanked

    def test_tags_link_to_the_tag_page(self):
        self.assertIn('href="../../tags/helm/"', self.page("generators", "demo"))
        catalog = self.page("generators")
        self.assertIn('href="../tags/helm/"', catalog)
        self.assertIn('data-tag="helm" aria-pressed="false"', catalog)
        for html in [*self.pages(), self.page("tags"), self.page("tags", "helm")]:
            self.assertNotRegex(html, r'href="[^"]*\?tags=')

    def test_images_have_alt_and_touch_icon(self):
        for html in [*self.pages(), self.page("tags"), self.page("privacy")]:
            for img in re.findall(r"<img\b[^>]*>", html):
                self.assertRegex(img, r'alt="[^"]+"', img)
            self.assertRegex(html, r'<link rel="apple-touch-icon" href="[^"]*apple-touch-icon.png">')
        self.assertTrue(os.path.exists(os.path.join(self.out, "apple-touch-icon.png")))

    def test_copy_buttons_and_wrapping(self):
        html = self.page("generators", "demo")
        for block in re.findall(r'<pre id="([^"]+)">', html):
            self.assertIn(f'data-copy="{block}"', html)
        self.assertGreaterEqual(html.count('class="copy icon-button"'), 4)
        with open(os.path.join(self.out, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"pre \{[^}]*white-space: pre-wrap")
        self.assertRegex(css, r"pre \{[^}]*overflow-x: hidden")

    def test_mobile_header_and_filters(self):  # CAT-9a, CAT-9d, CAT-9e
        html = self.page("generators")
        self.assertRegex(html, r'(?s)<nav id="site-nav">.*</nav>\s*<button type="button" id="theme"[^>]*hidden>.*?</button>\s*'
                               r'<button type="button" id="menu" class="icon-button" aria-label="Menu" aria-expanded="false" aria-controls="site-nav" hidden>')
        self.assertRegex(html, r'<button type="button" id="tag-toggle" class="chip" aria-expanded="false" aria-controls="tags" hidden>Filter by tag')
        self.assertIn('<symbol id="i-menu"', html)
        with open(os.path.join(self.out, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertIn("#menu, #tag-toggle { display: none; }", css)
        narrow = re.search(r"@media \(max-width: 48rem\) \{(.*?)\n\}", css, re.DOTALL).group(1)
        for rule in ('header.site[data-menu="closed"] nav { display: none; }', '.filters[data-tags="closed"] .tag-filter { display: none; }',
                     ".filters { position: static; }"):
            self.assertIn(rule, narrow)

    def css(self):  # the published stylesheets, style.css and the start page's harbour.css (CAT-71b)
        return "".join(read(self.out, name) for name in ("style.css", "harbour.css"))

    def test_words_wrap_between_words(self):  # CAT-9b
        css = self.css()
        self.assertRegex(css, r"\n\.facts dt \{[^}]*flex: none;")
        self.assertNotRegex(css, r"\.scan-head \{[^}]*display: flex")
        narrow = re.search(r"@media \(max-width: 60rem\) \{(.*?)\n\}", css, re.DOTALL).group(1)
        self.assertIn(".compat th:first-child { width: auto; }", narrow)

    def test_text_reaches_aa(self):  # CAT-54, CAT-59, CAT-69e
        css = self.css()
        colours = {n: (light, dark) for n, light, dark in re.findall(r"--([\w-]+): light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\);", css)}
        self.assertEqual({n: colours.get(n) for n in TOKENS}, TOKENS)  # both tables of "Visual identity"
        self.assertIn("--shadow-c: light-dark(rgb(28 27 58 / 6%), rgb(0 0 0 / 40%));", css)
        self.assertIn("--shadow-lift-c: light-dark(rgb(59 63 196 / 45%), rgb(0 0 0 / 50%));", css)
        grounds = ("bg", "bg-subtle", "surface", "accent-bg", "signal-bg")
        pairs = [(fg, bg) for fg in ("text", "text-muted", "accent", "accent-strong", "signal-text", "warn", "ok") for bg in grounds]
        pairs += [("on-signal", "signal"), ("on-accent", "accent"), ("on-teal", "teal"), ("text", "teal-bg"), ("warn", "warn-bg"), ("ok", "ok-bg"),
                  ("sc-light", "sc-hull-r"), ("sc-hull-r", "sc-light"), ("sc-teal-t", "on-teal"),  # the Generators and Recipes tiles
                  ("sc-ink", "sc-light"), ("text", "surface"), ("text-muted", "surface"), ("accent", "accent-bg"), ("on-accent", "accent"),
                  ("accent", "surface"), ("signal-text", "surface"), ("signal-text", "signal-bg")]  # the scene's labels and pills, a diagram's labels
        for fg, bg in pairs:
            for theme in (0, 1):
                self.assertGreaterEqual(contrast(colours[fg][theme], colours[bg][theme]), 4.5, (fg, bg, ("light", "dark")[theme]))
        # WCAG 2.2 1.4.11: 3:1 for the focus ring on every ground, field borders, a diagram's lines and the search button.
        for fg, bg in [("focus", g) for g in (*grounds, "sc-water")] + [("border-strong", g) for g in ("bg", "bg-subtle", "surface")] \
                + [("signal", "surface"), ("accent", "surface"), ("teal-line", "surface")]:
            for theme in (0, 1):
                self.assertGreaterEqual(contrast(colours[fg][theme], colours[bg][theme]), 3, (fg, bg, ("light", "dark")[theme]))
        # Opacity between 0 and 1 fades text below what its tokens reach; only a disabled control may. A step of an animation is no
        # resting state (CAT-69f), and the scene has no filter (CAT-69e).
        resting = re.sub(r"@keyframes [\w-]+ \{(?:[^{}]*\{[^}]*\})*[^{}]*\}", "", css)
        faded = {sel.strip() for sel, value in re.findall(r"([^{}]+)\{[^}]*opacity: ([.\d]+)", resting) if 0 < float(value) < 1}
        self.assertEqual(faded, {".chip:disabled", ".button:disabled"})
        self.assertNotRegex(css, r"[{;]\s*filter:")

    def test_colours_only_in_tokens(self):  # CAT-59, CAT-59a
        css = re.sub(r"/\*.*?\*/", "", self.css(), flags=re.DOTALL)
        rules = re.findall(r"([^{}]+)\{([^{}]*)\}", css)  # the innermost rules, also inside @media and @keyframes
        root = [body for sel, body in rules if sel.strip() == ":root"]
        self.assertEqual(len(root), 1)
        for name, value in re.findall(r"(--[\w-]+): ([^;]+);", root[0]):
            if re.search(r"#[0-9a-f]|rgb\(", value):  # a colour is a token with a light and a dark value
                self.assertRegex(value, r"^light-dark\((#[0-9a-f]{6}|rgb\([^)]*\)), (#[0-9a-f]{6}|rgb\([^)]*\))\)$", name)
        for selector, body in rules:
            if selector.strip() == ":root":
                continue
            for prop, value in re.findall(r"([\w-]+)\s*:\s*([^;]+)", body):
                value = re.sub(r'"[^"]*"|var\(--[\w-]+\)', "", value)
                where = f"{selector.strip()} {{ {prop}: {value} }}"
                self.assertNotRegex(value, r"#[0-9a-fA-F]{3,8}\b|\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix|light-dark)\(", where)
                self.assertFalse(set(re.findall(r"[a-z]+", value.lower())) & NAMED_COLOURS, where)

    def test_focus_ring_stands_off(self):  # CAT-59b
        css = self.css()
        self.assertRegex(css, r"\n:focus-visible \{[^}]*outline-offset: 2px;")
        for offset in re.findall(r"outline-offset: (-?[.\d]+)px", css):
            self.assertGreaterEqual(float(offset), 2)

    def test_fonts(self):  # CAT-60, CAT-71a
        css = self.css()
        faces = re.findall(r"@font-face \{([^}]*)\}", css)
        files = [f for f in faces if "url(" in f]
        self.assertEqual(sorted(re.search(r"font-family: (\w+);", f).group(1) for f in files), ["Manrope", "Sora"])
        for face in files:
            family = re.search(r"font-family: (\w+);", face).group(1)
            self.assertIn({"Sora": "font-weight: 100 800;", "Manrope": "font-weight: 200 800;"}[family], face)
            self.assertIn("font-display: swap;", face)
            for url in re.findall(r"url\(\"?([^)\"]*)\"?\)", face):
                self.assertEqual(os.path.dirname(url), f"fonts/{family.lower()}")
                for name in (url, f"fonts/{family.lower()}/OFL.txt"):
                    self.assertTrue(os.path.isfile(os.path.join(self.out, name)), name)
        for face in faces:
            if face not in files:  # the fallbacks: a face of the visitor's system, scaled
                self.assertRegex(re.search(r"src: ([^;]*);", face).group(1), r'^local\("[^"]+"\)(, local\("[^"]+"\))*$')
                self.assertIn("size-adjust:", face)
        self.assertNotIn("font-stretch", css)
        self.assertRegex(css, r'\n  --sans: Manrope, "Manrope fallback", ')
        self.assertRegex(css, r"\nbody \{[^}]*font: 500 16px/1.55 var\(--sans\);")
        self.assertRegex(css, r'\n  --display: Sora, "Sora fallback", ')
        self.assertIn("h1, h2, h3 { font-family: var(--display); font-weight: 600;", css)
        self.assertIn("\nbody { font-variant-ligatures: no-common-ligatures; }", css)  # "With --cache" keeps its two hyphens
        for gone in ("Archivo", "linear-gradient", ".hue-"):  # Chart Room and the look before (CAT-71a)
            self.assertNotIn(gone, css)

    def test_csp(self):  # CAT-60a, CAT-67g
        for path in glob.glob(os.path.join(self.out, "**", "index.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if "Content-Security-Policy" not in html:  # an alias of a moved post
                continue
            csp = re.search(r'Content-Security-Policy" content="([^"]*)"', html).group(1)
            self.assertIn("; font-src 'self';", csp, path)
            self.assertTrue(csp.endswith("; form-action 'self'"), path)
            self.assertNotIn("data:", csp, path)
            self.assertNotIn("unsafe-", csp, path)

    def test_touch_icon_and_og_image_are_opaque(self):  # CAT-61c
        for name in ("apple-touch-icon.png", "og.png"):
            with open(os.path.join(self.out, name), "rb") as f:
                header = f.read(33)
            self.assertEqual(header[25], 2, name)  # colour type 2: RGB, no alpha channel
        self.assertEqual(png_rows(os.path.join(self.out, "apple-touch-icon.png"))[3][0][:3], bytes.fromhex("f4f5fb"))  # the light --bg
        self.assertEqual(png_rows(os.path.join(self.out, "og.png"))[3][0][:3], bytes.fromhex("1c1b3a"))  # the dark --bg

    def test_notice(self):  # CAT-78, CAT-78a, CAT-78b, CAT-78c
        with open(os.path.join(HERE, "..", "NOTICE"), encoding="utf-8") as f:
            notice = f.read()
        for name in ('"kadet-hub"', "mark", "drawings", "Apache License 2.0", "All rights to them are", "only to refer to kadet-hub"):
            self.assertIn(name, notice.replace("\n", " "))
        for name in (*SCENE, "favicon.svg", "apple-touch-icon.png", "og.png", "base.png"):
            self.assertRegex(notice, rf"\n- catalog/site/\S*/{re.escape(name)}\b", name)
        for name in os.listdir(os.path.join(HERE, "..", "docs", "specs", "harbour")):
            if name.endswith(".svg"):
                self.assertIn(f"\n- docs/specs/harbour/{name}\n", notice)
        link = f'<a href="https://github.com/{OWNER}/registry/blob/main/NOTICE">NOTICE</a>'
        for path in glob.glob(os.path.join(self.out, "**", "index.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if "<footer" in html:
                self.assertIn(f"<p>The name kadet-hub, the mark and the drawings are not under the code's Apache-2.0 licence, as {link} states.</p>",
                              html.split('<footer class="site">')[1], path)
        with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:
            by_hand = f.read().split("\n## Verifying by hand\n")[1].split("\n## ")[0]
        self.assertIn("The genuine site is kadet-hub.org and the genuine artifacts are under\n`ghcr.io/kadet-hub`. Check them by their attestation, not by the look of a\npage", by_hand)
        imprint = self.page("imprint")
        self.assertIn(f'The name kadet-hub, the mark and the drawings are excluded from it, as <a href="https://github.com/{OWNER}/registry/blob/main/NOTICE" '
                      'rel="nofollow noopener">NOTICE</a> states.', imprint)

    def test_listing_steps_close_the_start_page(self):  # CAT-62, CAT-62a, CAT-11b
        home = self.page()
        self.assertLess(home.index('<h2 id="doors">Where to go next</h2>'), home.index('<h2 id="listing">'))
        route = re.search(r'<details class="route" open>\s*<summary><h2 id="listing">How a version gets listed</h2></summary>(.*?)</details>', home, re.DOTALL).group(1)
        self.assertEqual(re.findall(r"<h3>([^<]+)</h3>", route), ["Scanned", "Compiled in a sandbox", "Reviewed, signed and pinned"])
        self.assertIn('<a href="./guides/how-kadet-hub-works/">How kadet-hub works</a>', route)
        self.assertNotIn("<section", home[home.index('<h2 id="listing">'):home.index("</main>")])  # nothing after it
        js = self.js()
        self.assertIn('const route = document.querySelector(".route");', js)
        self.assertIn('route.open = wide.matches;', js)  # closed below 48rem, open from it; without JavaScript open

    def test_navigation(self):  # CAT-63, CAT-63a, CAT-67c, CAT-40a, CAT-47
        for parts in ((), ("generators",), ("guides", "how-kadet-hub-works")):
            nav = re.search(r'<nav id="site-nav">(.*?)</nav>', self.page(*parts), re.DOTALL).group(1)
            entries = [a or s for a, s in re.findall(r'<a href="[^"]*">([^<]+)</a>|<summary>([^<]+)</summary>', nav)]
            more = ["Playground", "Blog", "Use a generator", "Publish a generator", "Tags", "Kinds", "Compatibility", "Glossary", "GitHub"]
            self.assertEqual(entries, ["Quickstart", "Generators", "Recipes", "Stacks", "Guides", "More", *more], parts)
            self.assertEqual(nav.count("<a "), 14)
            disclosure = re.search(r'<details class="nav-more">\s*<summary>More</summary>\s*<div>(.*?)</div>\s*</details>', nav, re.DOTALL).group(1)
            self.assertEqual(re.findall(r'<a href="[^"]*">([^<]+)</a>', disclosure), more)
            self.assertEqual(re.findall(r'href="[./]*([a-z]+)/"', disclosure), ["playground", "blog", "tags", "kinds", "compatibility", "glossary"])
        js = self.js()
        self.assertIn('if (more.open) { more.open = false; more.querySelector("summary").focus(); }', js)  # Escape
        self.assertIn('more.addEventListener("focusout", (e) => { if (!more.contains(e.relatedTarget)) more.open = false; });', js)

    def test_hero_states_the_notice(self):  # CAT-65, LEG-5
        home = self.page()
        hero = home[home.index('<section class="home-hero wrap">'):home.index("</section>", home.index('<section class="home-hero wrap">'))]
        self.assertRegex(hero, r'</form>\s*<p class="disclaimer">Free of charge, as is and on a best-effort basis: use at your own risk\. '
                               rf'<a href="https://github.com/{OWNER}/registry/blob/main/TERMS.md#no-warranty">Terms</a></p>')
        with open(os.path.join(HERE, "..", "TERMS.md"), encoding="utf-8") as f:
            self.assertIn("\n## No warranty\n", f.read())

    def test_digests_in_code_panels(self):  # CAT-64, CAT-64a
        self.assertGreaterEqual(digests_shown(self, self.out), 4)

    def test_one_stylesheet(self):  # CAT-71, CAT-71b, CAT-72
        for path in glob.glob(os.path.join(self.out, "**", "index.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if "<footer" not in html:  # an alias of a moved post
                continue
            sheets = [os.path.normpath(os.path.join(os.path.dirname(path), h)) for h in re.findall(r'<link rel="stylesheet" href="([^"]*)"', html)]
            home = path == os.path.join(self.out, "index.html")
            self.assertEqual(sheets, [os.path.join(self.out, name) for name in (["style.css", "harbour.css"] if home else ["style.css"])], path)
            self.assertEqual('class="sc scene' in html, path == os.path.join(self.out, "index.html"), path)  # the scene on the start page only
        layouts = os.path.join(HERE, "site", "layouts")
        for name in ("harbour.html", "harbour-wide.html", "harbour-narrow.html", "harbour-crop.html", "live-edit.html"):
            users = [p for p in glob.glob(os.path.join(layouts, "**", "*.html"), recursive=True) if f'partial "{name}"' in read(p)]
            self.assertEqual([os.path.relpath(p, layouts) for p in users], {"harbour-wide.html": ["_partials/harbour.html"], "harbour-narrow.html": ["_partials/harbour.html"],
                                                                           "harbour-crop.html": ["_partials/harbour.html"]}.get(name, ["home.html"]), name)

    def test_head_band(self):  # CAT-73, CAT-73a, CAT-73h, CAT-77
        spots = {"generators": "catalog", "page": "generator", "recipes": "recipe", "chart-recipe": "recipe", "stacks": "barge", "playground": "basin",
                 "guides": "guide", "blog": "mast", "post": "mast", "quickstart": "pilot", "try": "pilot", "popularity": "bollard", "wanted": "bollard",
                 **dict.fromkeys(("tags", "tag", "kinds", "kind", "compatibility", "glossary", "stats", "security"), "gauge")}
        layouts = os.path.join(HERE, "site", "layouts")
        for name, drawing in spots.items():
            self.assertIn(f'{{{{ partial "spot.html" "{drawing}" }}}}', read(layouts, f"{name}.html"), name)
        prose = read(layouts, "prose.html")
        self.assertIn('{{ if $guide }}{{ partial "spot.html" "guide" }}{{ end }}', prose)  # guides only; legal pages none
        for path in glob.glob(os.path.join(self.out, "**", "index.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if "<main" not in html:
                continue
            main = html[html.index('<main id="main">'):html.index("</main>")]
            if path == os.path.join(self.out, "index.html"):
                self.assertNotIn("page-head", main)
                continue
            head = re.match(r'<main id="main">\s*(?:<article[^>]*>\s*)?<header class="page-head">(.*?)</header>', main, re.DOTALL)
            self.assertIsNotNone(head, path)  # the band opens the page and holds its h1
            self.assertEqual(len(re.findall(r"<h1\b", main)), 1, path)
            self.assertIn("<h1", head.group(1), path)
            legal = os.path.relpath(path, self.out).split(os.sep)[0] in ("imprint", "privacy")
            self.assertEqual('<svg class="sc spot"' in head.group(1), not legal, path)
        play = read(layouts, "playground.html")
        self.assertLess(play.index('<header class="page-head">'), play.index('<div id="pg-app"'))  # above the editor
        for path in glob.glob(os.path.join(self.out, "recipes", "*", "index.html")):
            self.assertIn('<p class="term-line">A recipe is packed cargo for one app: inventory classes, ready to load.</p>', read(path), path)
        self.assertIn('<span class="dest-sub">Packed cargo for one app</span>', self.page())

    def test_spot_drawing_rules(self):  # CAT-73c, CAT-73d, CAT-73e
        css = self.css()
        self.assertIn(".spot { align-self: center; height: 11.5rem; width: auto; margin: -1rem 0; overflow: visible; }", css)  # 184 px, 1rem into the padding
        self.assertRegex(css, r"\.page-head \{[^}]*align-items: center;[^}]*padding: 1\.75rem")
        narrow = re.findall(r"@media \(width < 48rem\) \{(.*?)\n\}", css, re.DOTALL)
        self.assertTrue(any("\n  .spot { display: none; }" in block for block in narrow))

    def test_version_steps(self):  # CAT-74
        html = self.page("generators", "demo")
        for version in ("1.10.0", "1.2.0"):
            block = html[html.index(f'id="v{version}"'):html.index("</details>", html.index(f'id="v{version}"'))]
            steps = re.findall(r'<h3><span class="station-n">(\d)</span>(\w+) <span class="who ?(\w*)">([^<]+)</span></h3>', block)
            self.assertEqual(steps, [("1", "Inventory", "", "Your project"), ("2", "Verify", "hub", "kadet-hub"), ("3", "Checks", "hub", "kadet-hub")], version)
            self.assertLess(block.index(">Checks <"), block.index("<h3>Record</h3>"))
            self.assertLess(block.index("<h3>Record</h3>"), block.index("<h3>Output diff</h3>"))

    def test_rail(self):  # CAT-75, CAT-19
        css = self.css()
        wide = re.search(r"@media \(min-width: 78rem\) \{(.*?)\n\}", css, re.DOTALL).group(1)
        self.assertIn(".with-rail:has(> .rail) { grid-template-columns: minmax(0, 1fr) 16.5rem; align-items: start; }", wide)
        self.assertIn("position: sticky;", re.search(r"\.with-rail > \.rail \{([^}]*)\}", wide).group(1))
        layouts = os.path.join(HERE, "site", "layouts")
        for name in ("chart-recipe.html", "prose.html", "page.html"):
            self.assertIn('<nav class="toc rail" aria-labelledby="toc">\n<details open>', read(layouts, name), name)
        self.assertIn('<nav class="toc rail"', self.page("guides", "how-kadet-hub-works"))

    def test_card_lists_span_the_column(self):  # CAT-79
        css = self.css()
        self.assertIn("@media (min-width: 64rem) { .columns { grid-template-columns: repeat(2, minmax(0, 1fr)); } }", css)
        self.assertNotRegex(css, r"\.(guide-list|columns)[^{]*\{[^}]*max-width: (?!none)")
        for parts in (("guides",), ("blog",), ("stacks",), ("recipes",)):
            self.assertIn('<ul class="guide-list columns">', self.page(*parts), parts)

    def test_text_spans_the_column(self):  # CAT-76: the band, the start page and the footer keep the only measure
        css = self.css()
        self.assertNotIn("max-width", re.search(r"\n\.prose-page \{([^}]*)\}", css).group(1))
        self.assertEqual(re.findall(r"\n([^\n{]+) \{[^}]*max-width: [\d.]+ch", css),
                         [":where(.page-head, main:has(> .home-hero), footer.site) :where(p, dd, blockquote, figcaption, ul:not([class]), ol:not([class]))"])

    def test_start_page(self):  # CAT-67, CAT-26a, CAT-67e
        home = self.page()
        order = ['<section class="home-hero wrap">', '<section class="harbour wrap"', '<section class="live-edit band"', '<h2 id="doors">Where to go next</h2>',
                 '<h2 id="selected">Selected guides</h2>', '<h2 id="listing">']
        self.assertEqual([home.index(m) for m in order], sorted(home.index(m) for m in order))
        hero = home[home.index(order[0]):home.index(order[1])]
        self.assertIn("<h1>", hero)
        self.assertIn('<p class="lead">', hero)
        self.assertEqual(home.count("<form"), 1)  # one search, in the hero (CAT-67e)
        self.assertIn('<form class="find"', hero)
        tiles = re.findall(r'<a class="dest" href="\./([a-z]+)/">.*?<span class="dest-name">(\w+)(?: <span class="dest-count">(\d+)(?: listed)?</span>)?</span>', home)
        guides = len(glob.glob(os.path.join(self.out, "guides", "*", "index.html")))
        stacks = self.page("stacks").count('<li><a href="../blog/')
        self.assertEqual(tiles, [("generators", "Generators", str(self.page("generators").count('<li class="card"'))), ("recipes", "Recipes", ""),
                                 ("stacks", "Stacks", str(stacks)), ("playground", "Playground", ""), ("quickstart", "Quickstart", ""),
                                 ("guides", "Guides", str(len([p for p in glob.glob(os.path.join(self.out, "guides", "*", "index.html")) if "<footer" in read(p)])))])
        self.assertGreater(guides, 10)
        self.assertEqual(tiles[0][2], "2")  # CAT-26a: old has no listed version; Recipes lists none of this index, so no count of 0
        self.assertNotIn(">0 listed<", home)
        self.assertNotIn('<ul class="cards', home)  # the catalog is on /generators/ (CAT-67a)
        self.assertLess(home.index('<ul class="dests">'), home.index(">Request a generator</a>"))
        self.assertLess(home.index(">Request a generator</a>"), home.index(">wanted generators</a>"))

    def test_start_page_lead(self):  # CAT-67l
        gets, demo, checks = re.findall(r'<p class="lead">(.*?)</p>', self.page().split('<form class="find"', 1)[0])
        self.assertIn("Kubernetes manifests and Terraform files", gets)
        self.assertIn('href="./try/"', demo)
        self.assertIn("a maintainer's review", checks)

    def test_start_page_moved_guides(self):  # CAT-67k, CAT-67m
        section = self.page().split('<h2 id="selected">Selected guides</h2>', 1)[1].split("</section>", 1)[0]
        links = re.findall(r'<a href="\./guides/([a-z0-9-]+)/">[^<]+</a>', section)
        marked = [os.path.basename(path)[:-3] for path in glob.glob(os.path.join(CONTENT, "guides", "*.md"))
                  if re.search(r"^selected:", front_matter(path), re.MULTILINE)]
        self.assertEqual(sorted(links), sorted(marked))  # each in one group, none lost to a value without a question
        self.assertLessEqual(set(MOVED_POSTS), set(marked))
        groups = re.findall(r"<h3>([^<]+\?)</h3>\s*<ul>\s*<li>", section)
        self.assertEqual((len(groups), section.count("<h3>"), section.count("<ul")), (5, 5, 5))

    def test_catalog_page(self):  # CAT-67a, CAT-8, CAT-10, CAT-11, CAT-16, CAT-5, CAT-6
        catalog, home = self.page("generators"), self.page()
        for marker in ('<input id="search" type="search" placeholder="Search 2 generators or kinds"', '<div id="tags" class="tag-filter"',
                       '<select id="sort">', '<p id="result" class="result" aria-live="polite">', '<p id="empty" class="empty" hidden>'):
            self.assertIn(marker, catalog)
            self.assertNotIn(marker, home)
        self.assertEqual(re.findall(r'data-name="([^"]+)"', catalog), ["demo", "plain"])
        self.assertIn('<link rel="canonical" href="https://kadet-hub.org/generators/">', catalog)
        self.assertIn("<h1>Kapitan generator catalog</h1>", catalog)
        meta = lambda html: re.search(r'<title>([^<]*)</title>.*?<meta name="description" content="([^"]*)"', html, re.DOTALL).groups()
        self.assertNotEqual(meta(catalog), meta(home))
        self.assertFalse(os.path.exists(os.path.join(self.out, "generators", "index.md")))  # the /generators/* cascade misses the page itself
        self.assertFalse(os.path.exists(os.path.join(self.out, "generators", "badge.json")))
        for guide in ("apiserver-dry-run", "same-app", "config-tools"):  # guides that link the catalog
            self.assertIn('href="../../generators/">', self.page("guides", guide), guide)
        with open(os.path.join(self.out, "llms.txt"), encoding="utf-8") as f:
            self.assertIn("\n- [Catalog](https://kadet-hub.org/generators/): all generators", f.read())

    def test_start_page_search(self):  # CAT-67b, CAT-67f, CAT-67e
        home = self.page()
        form = re.search(r'<form class="find" (.*?)</form>', home, re.DOTALL).group(0)
        self.assertIn('<form class="find" action="./generators/" method="get" role="search">', form)
        self.assertRegex(form, r'<input id="q" name="q" type="search" placeholder="Search 2 generators"')
        self.assertRegex(form, r'<label class="visually-hidden" for="q">Find a generator by name, kind or the software it is built for</label>')
        self.assertIn('<button type="submit" class="button primary">Search</button>', form)
        self.assertNotIn("q-narrow", home)
        self.assertIn('search.value = params.get("q") || "";', self.js())

    def test_phone_windows(self):  # CAT-67d, CAT-67h, CAT-67j
        home = self.page()
        stations = re.findall(r'<li class="station" id="station-(\d)"[^>]*>\s*<svg class="sc crop" viewBox="0 (\d+) 380 316" aria-hidden="true"><use href="#hn"/></svg>', home)
        self.assertEqual([n for n, _ in stations], ["1", "2", "3", "4", "5"])
        css = self.css()
        self.assertIn("@media (width >= 48rem) { .scene-narrow { display: none; } }", css)
        self.assertRegex(css, r"@media \(width < 48rem\) \{\n  \.scene-wide \{ display: none; \}")
        self.assertNotRegex(css, r"@media \((max|min)-width: 48rem\) \{[^@]*\.scene-(wide|narrow)")
        names = re.findall(r'<svg class="sc scene scene-(wide|narrow)"[^>]* role="img" aria-label="([^"]+)"', home)
        self.assertEqual([w for w, _ in names], ["wide", "narrow"])
        self.assertEqual(names[0][1], names[1][1])
        self.assertIn('<button type="button" class="button scene-whole" aria-expanded="false" hidden>Show whole harbour</button>', home)
        js = self.js()
        self.assertIn('whole.textContent = open ? "Show one station" : "Show whole harbour";', js)
        self.assertIn('whole.setAttribute("aria-expanded", String(open));', js)
        self.assertIn(".harbour.live .scene-frame.whole .scene-bar { position: sticky; bottom: 0; }", css)  # open, it stays at the drawing's foot

    def test_figure_texts(self):  # CAT-66, CAT-66g, CAT-66h, CAT-66o, CAT-69
        home = self.page()
        with open(os.path.join(RUN, "README.md"), encoding="utf-8") as f:
            date = re.search(r"Recorded on (\d{4}-\d\d-\d\d)\.", f.read()).group(1)
        self.assertIn(f"<p>Recorded on {date}, not necessarily the latest version</p>", home)
        station = home[home.index('id="station-2"'):home.index('id="station-3"')]
        self.assertIn("A pass proves that the release workflow of kadet-hub/registry built the artifact with this digest.", station)
        self.assertIn("It does not prove that a generator is harmless in your project, so review the compiled output before you apply it.", station)
        self.assertIn(f'<a href="https://github.com/{OWNER}/registry/blob/main/docs/consumers.md#what-a-listing-covers">What a listing covers</a>', station)
        with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:
            self.assertIn("\n## What a listing covers\n", f.read())
        figure = home[home.index('<section class="harbour wrap"'):home.index("</section>", home.index('<section class="harbour wrap"'))]
        self.assertNotRegex(figure, r"Kapitan (verifies|checks)(?! nothing)")
        note = re.search(r'<p class="note station-note">(.*?)</p>', home, re.DOTALL).group(1)
        for words in (f"recorded on {date} with Kapitan 0.36.3", "helm-vs-terraform</a> example", "temporary paths shortened to <code>&lt;tmp&gt;</code>",
                      "⋯ marks lines left out", "a digest is shortened to its first and last eight characters", "a long command is folded at its flags",
                      "Each whole digest stands in station 1", "a long line continues indented on the next one"):
            self.assertIn(words, note)
        self.assertIn('<h2 id="harbour-title" class="visually-hidden">One compile in five stations</h2>', home)
        self.assertEqual(len(re.findall(r'<svg class="sc scene scene-(?:wide|narrow)"', home)), 2)  # inline SVG (CAT-69)
        self.assertNotIn('class="copy', figure)  # CAT-9c: nothing in the figure is meant to be copied
        self.assertNotIn('class="copy', home[home.index('<section class="live-edit'):home.index("</section>", home.index('<section class="live-edit'))])

    def test_figure_plays_once_with_tabs(self):  # CAT-66a, CAT-66c, CAT-66d, CAT-66e, CAT-66i, CAT-66j, CAT-66k, CAT-66q
        home, js, css = self.page(), self.js(), self.css()
        self.assertEqual(re.findall(r'<li class="station" id="station-\d" data-n="\d" data-ms="(\d+)">', home), ["2500", "2800", "3900", "2400", "2400"])
        self.assertIn('<ol class="stations">', home)  # the static list, in order
        self.assertIn('<button type="button" class="button scene-play" hidden>Play</button>', home)
        self.assertIn('if (harbour && !matchMedia("(prefers-reduced-motion: reduce)").matches) {', js)
        self.assertIn('if (e.intersectionRatio >= 0.9 || e.intersectionRect.height >= innerHeight * 0.9)', js)
        self.assertIn("Number(panels[at - 1].dataset.ms)", js)
        for role in ('tablist.setAttribute("role", "tablist");', 't.setAttribute("role", "tab");', 'panels[i].setAttribute("role", "tabpanel");',
                     't.setAttribute("aria-selected", String(i + 1 === n));'):
            self.assertIn(role, js)
        self.assertIn('tablist.addEventListener("focusin"', js)
        self.assertIn('harbour.addEventListener("pointermove", (e) => { if (timer && (e.movementX || e.movementY)', js)
        self.assertIn('harbour.classList.add("live", "idle");', js)
        self.assertNotIn("harbour", re.sub(r"//.*", "", read(HERE, "site", "static", "theme.js")))  # CAT-66j: only site.js sets the playing layout
        figure_js = js[js.index("const harbour = "):js.index("// The live edit")]
        for live in ("aria-live", '"status"', '"alert"', '"log"'):  # CAT-66k
            self.assertNotIn(live, figure_js)
        figure = home[home.index('<section class="harbour wrap"'):home.index("</section>", home.index('<section class="harbour wrap"'))]
        self.assertNotRegex(figure, r'aria-live|role="(status|alert|log)"')
        for rule in (".harbour.live .station { grid-area: 1 / 1; }", ".harbour.live .station:not(.on) { visibility: hidden; }",
                     ".harbour.live .h-st:not(.on, .done) :is(.h-row, .h-tick, .h-load, .h-cable, .h-puff, .h-parcel) { opacity: 0; }",
                     ".harbour.idle .scene * { animation: none !important; }"):
            self.assertIn(rule, css)
        self.assertNotRegex(css, r"(^|\n)\.(station|stations|station-text|station-out|term)( |,)[^{]*\{[^}]*(display: none|visibility: hidden)")  # without .live the list stands
        self.assertIn("@media (prefers-reduced-motion: reduce) { * { transition: none !important; animation: none !important; } }", css)

    def test_selected_station_marked_by_more_than_colour(self):  # CAT-66l
        css = self.css()
        tab = re.search(r'\n\.station-tab\[aria-selected="true"\] \{([^}]*)\}', css).group(1)
        self.assertIn("border-bottom-width: 4px;", tab)
        self.assertNotIn("inset", tab)  # forced colours drop a shadow
        self.assertIn(".h-pin.on .h-pin-ring { display: block; }", css)
        self.assertIn(".h-pin-ring { display: none; fill: none; stroke: var(--accent); stroke-width: 2; }", css)
        self.assertIn(".h-pin.on .h-pin-dot { fill: var(--accent); transform: scale(1.7); }", css)

    def test_figure_in_print(self):  # CAT-66m
        block = "".join(re.findall(r"@media print \{(.*?)\n\}", self.css(), re.DOTALL))
        for rule in (":root, :root[data-theme], .dark-panel { color-scheme: light; }", ".harbour.live .station-tabs, .scene-bar, .term-more { display: none; }",
                     ".harbour.live .station:not(.on) { visibility: visible; }", ".harbour.live .station { grid-area: auto; }",
                     ".harbour.live .term pre { max-height: none; overflow: visible; }"):
            self.assertIn(rule, block)

    def test_live_edit(self):  # CAT-68 to CAT-68h
        home = self.page()
        live = home[home.index('<section class="live-edit band"'):home.index("</section>", home.index('<section class="live-edit band"'))]
        self.assertNotRegex(home[:home.index('<section class="live-edit band"')].rsplit("</form>", 1)[-1], r"<form\b")  # CAT-68g
        self.assertNotIn("<form", live)
        self.assertNotIn("data-goatcounter-click", live)  # CAT-68e
        field = re.search(r"<input id=\"le-bucket\"[^>]*>", live).group(0)
        pattern = "(?!(?:y|n|yes|no|on|off|true|false|null)$)[a-z][a-z0-9\\-]{1,61}[a-z0-9]"
        for attr in ('type="text"', 'value="example-shop-uploads-prod"', 'minlength="3"', 'maxlength="63"', f'pattern="{pattern}"',
                     'autocapitalize="none"', 'autocorrect="off"', 'spellcheck="false"'):
            self.assertIn(attr, field)
        self.assertRegex(live, r'<div class="le-fields" hidden>')  # CAT-68f: no JavaScript, no fields
        self.assertEqual(re.findall(r"<option>([^<]+)</option>", live), ["eu-central-1", "eu-west-1", "us-east-1"])
        self.assertEqual(re.findall(r'<mark data-le="(\w+)">([^<]+)</mark>', live),
                         [("bucket", "example-shop-uploads-prod"), ("region", "eu-central-1"), ("bucket", "example-shop-uploads-prod"), ("region", "eu-central-1")])
        self.assertEqual(len(re.findall(r'class="ln le-static cl i2"', live)), 2)  # the run's values as text
        self.assertIn("Your browser only substitutes the two values into excerpts of what Kapitan 0.36.3 rendered for the helm-vs-terraform example.", live)  # CAT-68a
        self.assertIn('open the <a href="./playground/">Playground</a>', live)  # CAT-68b
        js = self.js()
        edit = js[js.index("const liveEdit = "):js.index("// CAT-19")]
        self.assertIn("m.textContent = value", edit)  # CAT-68c
        self.assertIn('new RegExp(`^(?:${bucket.pattern})$`, "v")', edit)  # CAT-68d: the field's own pattern
        self.assertIn("if (regions.includes(region.value))", edit)
        for gone in ("innerHTML", "outerHTML", "insertAdjacentHTML", "DOMParser", "createContextualFragment", "localStorage", "sessionStorage",
                     "cookie", "history", "location", "URLSearchParams", "fetch(", "sendBeacon", "XMLHttpRequest", "Image(", "WebSocket"):
            self.assertNotIn(gone, edit)  # CAT-68c, CAT-68e, CAT-68h
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        accept, refuse = ["abc", "example-shop-uploads-prod", "yes1", "a" * 63], ["ab", "yes", "off", "123", "2026-11-21", "1.5", "abc-", "Abc", "a.b", "a" * 64]
        script = f"const p = new RegExp({json.dumps('^(?:' + pattern + ')$')}, 'v'); console.log(JSON.stringify({json.dumps(accept + refuse)}.map((v) => p.test(v))));"
        result = json.loads(subprocess.run([node, "-e", script], check=True, capture_output=True, text=True).stdout)
        self.assertEqual(result, [True] * len(accept) + [False] * len(refuse))

    def test_counter_sees_no_query(self):  # CAT-25a
        for path in glob.glob(os.path.join(self.out, "**", "index.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if "<footer" in html:
                self.assertIn('<meta name="referrer" content="strict-origin">', html, path)
        for parts, settings in (((), False), (("generators",), True), (("recipes",), True), (("generators", "demo"), False)):
            self.assertEqual("""data-goatcounter-settings='{"no_onload": true}'""" in self.page(*parts) or
                             'data-goatcounter-settings="{&quot;no_onload&quot;: true}"' in self.page(*parts), settings, parts)
        js = self.js()
        self.assertIn('history.replaceState(history.state, "", location.pathname + location.hash);\n    window.goatcounter.count();', js)

    def test_code_keeps_its_lines_from_48rem(self):  # CAT-9, CAT-9f, CAT-9g
        css = self.css()
        self.assertRegex(css, r"\npre \{[^}]*white-space: pre;")
        narrow = re.search(r"@media \(width < 48rem\) \{\n  pre \{ white-space: pre-wrap;[^\n]*\n(.*?)\n\}", css, re.DOTALL)
        self.assertIsNotNone(narrow)
        self.assertEqual(len(re.findall(r"white-space: pre-wrap", css)), 1)  # below 48rem only
        js = self.js()
        self.assertIn('pre.classList.toggle("more-x", over && pre.scrollWidth - pre.clientWidth - pre.scrollLeft > 1);', js)
        self.assertIn(':is(.snippet, .highlight, .term, .diff-wrap):has(> pre.more-x)::after { content: "scroll →";', css)
        # CAT-9g: every word of a panel line is a span, and a span longer than 24 characters has no place left to cut.
        for html in (self.page(), self.page("generators", "demo")):
            for line in re.findall(r'<span class="(?:ln[^"]*|)cl[^"]*">(.*?)</span>(?=<span class="(?:ln|cl|fold)|\n|$)', html):
                for token in re.findall(r'<span class="tk">(.*?)</span>(?=<span class="tk">| |$)', line):
                    text = DIGEST.sub("sha256:" + "x" * 17, code(token))
                    if len(text) > 24:
                        self.assertNotRegex(text[:-1], r"/|@|,|\":", token)

    def test_warnings_open_with_the_icon(self):  # CAT-59c
        self.assertGreater(warnings_open_with_the_icon(self, self.out), 0)
        self.assertIn('<symbol id="i-warning" viewBox="0 0 24 24">', self.page())

    def test_verify_command_is_folded_at_its_flags(self):  # CAT-66n, CAT-2
        html = self.page("generators", "demo")
        rows = code(re.search(r'<pre id="verify-0"><code>(.*?)</code></pre>', html, re.DOTALL).group(1)).split("\n")
        self.assertGreater(len(DIGEST.sub("sha256:" + "x" * 17, " ".join(r.removesuffix(" \\").strip() for r in rows))), 100)
        self.assertEqual(rows[0], "gh attestation verify \\")
        for row in rows[1:]:
            self.assertRegex(row, r"^  \S", row)  # the hang of the command on main
            words = row.removesuffix(" \\").split()
            self.assertTrue(len(words) == 1 or (len(words) == 2 and words[0].startswith("--")), row)  # a flag with its value, or one argument
        self.assertTrue(all(r.endswith(" \\") for r in rows[:-1]) and not rows[-1].endswith("\\"))

    def test_ids_are_unique(self):  # CAT-69h
        for parts in ((), ("generators",), ("generators", "demo")):
            ids = re.findall(r'\sid="([^"]+)"', self.page(*parts))
            self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [], parts)

    def test_unsafe_recorded_pin_stops_the_build(self):  # CAT-66f
        for change in ({"yanked": "renders a broken Service"}, {"advisories": ["GHSA-2345-6789-cfgh"]}):
            index = {"serial": 1, "generators": {"kubernetes": {"1.16.0": dict(record("7"), **change)}}}
            with tempfile.TemporaryDirectory() as tmp, self.assertRaises(subprocess.CalledProcessError) as failed:
                build(index, tmp, capture=True)
            self.assertIn("the recorded run pins kubernetes 1.16.0, which the index lists as yanked or with an advisory", failed.exception.stdout)
        with tempfile.TemporaryDirectory() as tmp:  # a listed pin, or another version yanked: the site builds
            build({"serial": 1, "generators": {"kubernetes": {"1.16.0": record("7"), "1.17.0": record("8", yanked="broken")}}}, tmp)

    def test_missing_recorded_pin_stops_the_build(self):  # CAT-66f
        with tempfile.TemporaryDirectory() as tmp:  # the release's setting; the check runs before anything is fetched
            path = os.path.join(tmp, "index.json")
            with open(path, "w", encoding="utf-8") as f:
                json.dump({"serial": 1, "generators": {"kubernetes": {"1.15.0": record("7")}}}, f)
            failed = subprocess.run([os.path.join(HERE, "build"), path, os.path.join(tmp, "out")],
                                    env=dict(os.environ, OWNER=OWNER, CATALOG_OFFLINE="1", CATALOG_RECORDED_PINS="required"),
                                    capture_output=True, text=True, timeout=120, check=False)
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("the recorded run pins kubernetes 1.16.0, which the index does not list", failed.stdout)

    def js(self):
        with open(os.path.join(self.out, "site.js"), encoding="utf-8") as f:
            return f.read()

    def test_targets_reach_24px(self):  # CAT-55
        css = self.css()
        for selector in (".fact-link", ".permalink"):
            rule = re.search(rf"^{re.escape(selector)} \{{([^}}]*)\}}", css, re.MULTILINE).group(1)
            self.assertIn("min-width: 24px;", rule, selector)
            self.assertIn("min-height: 24px;", rule, selector)

    def test_issue_forms_are_linked(self):
        links = [__import__("html").unescape(h) for h in re.findall(r'href="([^"]*issues/new[^"]*)"', self.page("generators", "demo"))]
        self.assertIn(f"https://github.com/{OWNER}/registry/issues/new?generator=demo&template=generator-report.yml&title=%5Breport%5D+demo%3A+&version=1.10.0", links)
        self.assertIn(f"https://github.com/{OWNER}/registry/issues/new?template=generator-request.yml", self.page())  # CAT-67
        for form in ("generator-report", "generator-request"):
            self.assertTrue(os.path.isfile(os.path.join(HERE, "..", ".github", "ISSUE_TEMPLATE", f"{form}.yml")))

    def test_quickstart_linked(self):  # CAT-40, CAT-40a, CAT-40b
        nav = re.search(r'<nav id="site-nav">(.*?)</nav>', self.page(), re.DOTALL).group(1)
        self.assertRegex(nav, r'^\s*<a href="\./quickstart/">Quickstart</a>\s*<a href="\./generators/">Generators</a>')  # CAT-67c
        recipes = glob.glob(os.path.join(self.out, "recipes", "*", "index.html"))
        self.assertGreater(len(recipes), 30)
        for path in recipes:
            with open(path, encoding="utf-8") as f:
                self.assertIn('<h2 id="s-fetching-it">Fetching it</h2>\n<p>The <a href="../../quickstart/">quickstart</a>', f.read(), path)
        page = self.page("quickstart")
        # Not listed in this index: no steps, the recipe page instead.
        self.assertIn(f'<p class="warning">{WARNING}The uptime-kuma recipe has no version this page can pin right now.', page)
        self.assertNotIn("<pre", page)

        def links(heading):
            section = page.split(f">{heading}</h2>", 1)[1].split("<h2", 1)[0]
            return [posixpath.normpath(posixpath.join("/quickstart/", h)) for h in re.findall(r'href="([^"#]+)"', section)]
        kustomize = sorted(f"/guides/{os.path.basename(p)[:-3]}" for p in glob.glob(os.path.join(HERE, "site", "content", "guides", "kustomize-*.md")))
        self.assertEqual(len(kustomize), 3)
        for heading, posts in (("Coming from Helm?", ["/guides/helm-chart-vs-kapitan-inventory", "/guides/same-app", "/guides/bitnami-chart-alternatives"]),
                               ("Coming from Kustomize?", ["/guides/same-app", *kustomize])):
            for post in posts:
                self.assertIn(post, links(heading))
                self.assertTrue(os.path.isfile(os.path.join(self.out, post.strip("/"), "index.html")), post)

    def test_stacks_linked(self):  # CAT-47
        nav = re.search(r'<nav id="site-nav">(.*?)</nav>', self.page(), re.DOTALL).group(1)
        self.assertRegex(nav, r'<a href="\./recipes/">Recipes</a>\s*<a href="\./stacks/">Stacks</a>')
        with open(os.path.join(self.out, "llms.txt"), encoding="utf-8") as f:
            using = f.read().split("\n## Using generators\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("\n- [Stacks](https://kadet-hub.org/stacks/): ", using)

    def test_conversion_events(self):  # CAT-42
        recipe = self.page("recipes", "miniflux")  # from main: the git fetch inventory
        self.assertIn('data-copy="fetch" aria-label="Copy fetch inventory" data-goatcounter-click="copy-fetch-inventory/recipes/miniflux" '
                      'data-goatcounter-title="Copy fetch inventory" hidden>', recipe)
        self.assertRegex(recipe, r'<a href="https://github\.com/kadet-hub/recipes/tree/[0-9a-f]{40}/miniflux" '
                                 r'data-goatcounter-click="source-repo/recipes/miniflux">kadet-hub/recipes</a>')
        generator = self.page("generators", "demo")
        verify = re.findall(r'data-copy="(verify-\d+)" aria-label="Copy verify command for [^"]+" data-goatcounter-click="copy-verify/generators/demo" '
                            r'data-goatcounter-title="Copy verify command for [^"]+"', generator)
        self.assertEqual(verify, re.findall(r'<pre id="(verify-\d+)">', generator))
        self.assertIn('<a href="https://github.com/example/demo" data-goatcounter-click="source-repo/generators/demo">', generator)
        self.assertNotIn("data-goatcounter-click", re.sub(r'data-copy="(fetch|verify-\d+)"[^>]*>|<a href="[^"]*" data-goatcounter-click="source-repo/[^"]*">', "",
                                                            recipe + generator))  # nothing else
        self.assertIn("is counted as an event", self.page("privacy"))
        with open(os.path.join(HERE, "site", "static", "count.js"), encoding="utf-8") as f:
            self.assertIn('document.querySelectorAll("*[data-goatcounter-click]")', f.read())  # bound on load

    def test_tags_page_and_glossary(self):
        with open(os.path.join(HERE, "..", "policy", "tags.yaml"), encoding="utf-8") as f:
            tags, tag = {}, None  # top-level keys and their fields; no PyYAML on the runner's python
            for line in f:
                if m := re.match(r"^([a-z]+):$", line):
                    tag = tags.setdefault(m.group(1), set())
                elif (m := re.match(r"^  ([a-z]+): \S", line)) and tag is not None:
                    tag.add(m.group(1))
        with open(os.path.join(HERE, "..", "policy", "manifest.schema.json"), encoding="utf-8") as f:
            enum = json.load(f)["properties"]["tags"]["items"]["enum"]
        self.assertEqual(sorted(tags), sorted(enum))
        for name, fields in tags.items():
            self.assertTrue({"title", "means", "assign", "not"} <= fields, name)
        page = self.page("tags")
        for tag in enum:
            self.assertIn(f'id="{tag}"', page)
        self.assertIn('href="../tags/helm/">1 generator tagged helm</a>', page)
        self.assertIn("No generator tagged ci yet.", page)
        catalog = self.page("generators")
        self.assertIn('data-tag="helm" aria-pressed="false" title="Renders a Helm chart or builds on one."><svg class="icon" aria-hidden="true"><use href="#i-tag-helm"/></svg>helm <span class="count">(1)</span>', catalog)
        self.assertIn('href="../tags/"', catalog)
        glossary = self.page("glossary")
        self.assertIn('href="https://kapitan.dev/"', glossary)
        self.assertIn('id="index"', glossary)

    def test_glossary(self):  # CAT-13a
        html = self.page("glossary")
        terms = re.findall(r'<dt id="([^"]*)">([^<]*)</dt>', html)
        ids = [i for i, _ in terms]
        self.assertGreaterEqual(len(ids), 31)
        self.assertEqual(len(ids), len(set(ids)))
        for i in ids:
            self.assertRegex(i, r"^[a-z]+(-[a-z]+)*$")
        ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)]
        (terms_ld,) = [b for b in ld if b.get("@type") == "DefinedTermSet"]
        self.assertEqual([(t["@type"], t["url"], t["name"]) for t in terms_ld["hasDefinedTerm"]],
                         [("DefinedTerm", f"https://kadet-hub.org/glossary/#{i}", n) for i, n in terms])
        for t in terms_ld["hasDefinedTerm"]:
            self.assertTrue(t["description"], t["name"])
            self.assertNotRegex(t["description"], r"</?(?:a|code)\b|&\w+;", t["name"])  # plain text
        for other in ("index.html", os.path.join("generators", "demo", "index.html")):
            with open(os.path.join(self.out, other), encoding="utf-8") as f:
                self.assertNotIn("DefinedTermSet", f.read())
        title = re.search(r"<title>(.*?)</title>", html).group(1)
        desc = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
        for text in (title, desc):  # CAT-11a
            self.assertIn("Kapitan", text)
            self.assertIn("Kubernetes", text)
        linked = set()
        for root, _, files in os.walk(self.out):
            for name in files:
                if name == "index.html" and os.path.relpath(root, self.out) != "glossary":
                    with open(os.path.join(root, name), encoding="utf-8") as f:
                        linked.update(re.findall(r'href="[^"]*glossary/#([a-z-]+)"', f.read()))
        self.assertEqual(sorted(set(ids) - linked), [])
        self.assertEqual(sorted(linked - set(ids)), [])

    def test_legal_pages_and_notices(self):
        for html in self.pages():
            self.assertIn("not affiliated with or endorsed by the Kapitan project or kapicorp", html)
            self.assertIn("as is and on a best-effort basis: use at your own risk", html)
            for href in ("privacy/", "imprint/", "registry/blob/main/TERMS.md", "SECURITY.md#removal-requests"):
                self.assertIn(href, html)
            self.assertIn(f'<a href="https://github.com/{OWNER}/registry">', html[html.index('<footer class="site">'):])  # CAT-57
        demo = self.page("generators", "demo")
        versions = demo[demo.index('id="versions"'):demo.index('id="v1.10.0"')]
        self.assertIn("use at your own risk", versions)
        privacy = self.page("privacy")
        self.assertIn("GitHub Pages", privacy)
        self.assertIn("localStorage", privacy)
        self.assertIn("Art. 77", privacy)
        self.assertIn("§ 5 DDG", self.page("imprint"))
        imprint = self.page("imprint")
        for heading in ("Consumer dispute resolution", "Liability for content", "Liability for links", "Copyright"):  # LEG-1a
            self.assertIn(f">{heading}</h2>", imprint)
        self.assertIn("§ 36 VSBG", imprint)
        # LEG-1: the operator's name and the c/o address, no placeholder left.
        self.assertIn("Danny Heinrich<br>", imprint)
        self.assertIn("69214 Eppelheim", imprint)
        self.assertIn("The controller is the operator of kadet-hub named in the", privacy)
        self.assertNotIn("Heinrich", privacy)
        for page in (imprint, privacy):
            self.assertNotIn("tbd", page)
            self.assertNotIn("placeholders", page)
        with open(os.path.join(HERE, "..", "README.md"), encoding="utf-8") as f:
            self.assertIn("not affiliated with or endorsed by\nthe Kapitan project or kapicorp", f.read())

    def test_scan_record_and_sbom(self):
        html = self.page("generators", "demo")
        latest = html[html.index('id="v1.10.0"'):html.index('id="v1.2.0"')]
        self.assertIn('href="https://github.com/kadet-hub/registry/actions/runs/42">release run</a>', latest)
        self.assertIn("<code>dddddddddddd</code>, with 1 reviewed exception.", latest)
        self.assertIn("<strong>Secrets</strong> <span class=\"tool\">gitleaks 8.30.1</span>", latest)
        self.assertIn('href="../../generators/demo/1.10.0.spdx.json" download', latest)
        self.assertNotRegex(latest, r"(?i)\bsecure\b|score")
        with open(os.path.join(self.out, "generators", "demo", "1.10.0.spdx.json"), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["spdxVersion"], "SPDX-2.3")
        older = html[html.index('id="v1.2.0"'):html.index('id="v1.0.0"')]
        self.assertIn("No scan record", older)
        self.assertIn("No SBOM attestation for this version.", older)
        self.assertIn("<span>Scanned 2026-10-10</span>", self.card("demo"))

    def test_output_diff(self):  # CAT-27
        html = self.page("generators", "demo")
        latest = html[html.index('id="v1.10.0"'):html.index('id="v1.2.0"')]
        self.assertIn('Fixture output against <a href="#v1.2.0">1.2.0</a>: 1 file, 1 hunk.', latest)
        code = re.search(r'<pre class="diff"><code>(.*?)</code></pre>', latest, re.DOTALL).group(1)
        self.assertIn("-&lt;script&gt;alert(4)&lt;/script&gt;", code)  # text, not markup
        self.assertNotIn("<", code)
        clean = DIFF.replace("\x1b", "").replace("\u202e", "").replace("\r", "")
        self.assertEqual(_unescape(code), "\n".join(clean.split("\n")[:150]))  # control characters removed, 150 lines
        self.assertIn("Truncated after 150 lines; 50 more in the download.", latest)
        self.assertIn('href="../../generators/demo/1.10.0.output.diff" download', latest)
        with open(os.path.join(self.out, "generators", "demo", "1.10.0.output.diff"), encoding="utf-8", newline="") as f:
            self.assertEqual(f.read(), DIFF)  # the attested text unchanged
        older = html[html.index('id="v1.2.0"'):html.index('id="v1.0.0"')]
        self.assertIn("No output diff recorded", older)
        self.assertIn("No output diff: no earlier listed version.", self.page("generators", "plain"))
        with (tempfile.TemporaryDirectory() as tmp,  # a record without a verified text
              open(os.path.join(build({"serial": 1, "generators": {"g": {"1.0.0": dict(record("e"), output_diff=OUTPUT_DIFF)}}}, tmp),
                                "generators", "g", "index.html"), encoding="utf-8") as f):
            page = f.read()
        self.assertIn("The diff text has no verified attestation.", page)
        self.assertNotIn("output.diff", page)

    def test_llms_txt(self):  # CAT-16
        with open(os.path.join(self.out, "llms.txt"), encoding="utf-8") as f:
            text = f.read()
        self.assertTrue(text.startswith("# kadet-hub\n\n> "))
        for link in ("generator-template/blob/main/AGENTS.md", "docs/authors.md", "policy/imports.txt", "policy/tags.yaml", "kadet-hub.org/glossary/"):
            self.assertIn(link, text)
        self.assertEqual(re.findall(r"(?m)^## (.+)$", text)[-4:], ["Generators", "Guides", "Recipes", "Optional"])
        self.assertIn("\n- [Kafka on Kubernetes in KRaft mode under Strimzi](https://kadet-hub.org/recipes/kafka/index.md): Bitnami kafka Helm chart alternative: Kapitan", text)  # CAT-37b
        self.assertEqual(text.count("](https://kadet-hub.org/recipes/"), 78)
        self.assertIn("\n- [cert-manager on Kubernetes, matched to its chart object by object](https://kadet-hub.org/recipes/cert-manager/index.md): cert-manager Helm chart alternative:", text)  # CAT-37c
        self.assertIn("\n- [demo](https://kadet-hub.org/generators/demo/index.md): <script>alert(1)</script>\n", text)  # text, as typed
        self.assertIn("\n- [plain](https://kadet-hub.org/generators/plain/index.md): Renders a [ConfigMap](x) ## Not a heading 31m*bold*\n", text)
        self.assertNotIn("generators/old/", text)  # CAT-26: no listed version
        self.assertIn("\n- [Writing a Kapitan generator](https://kadet-hub.org/guides/writing-a-kapitan-generator/index.md): How to write a reusable", text)
        self.assertEqual(text.count("](https://kadet-hub.org/guides/"), 29)
        self.assertIn("\n- [Kinds](https://kadet-hub.org/kinds/): ", text)  # CAT-29: the index, not kind pages
        self.assertIn("\n- [Compatibility](https://kadet-hub.org/compatibility/): ", text)  # CAT-30
        self.assertIn("\n- [Wanted generators](https://kadet-hub.org/wanted/): ", text)  # CAT-31
        self.assertIn("\n- [Statistics](https://kadet-hub.org/stats/): ", text)  # CAT-33
        self.assertNotIn("kinds/gateway", text)

    def markdown(self, *parts):
        with open(os.path.join(self.out, *parts, "index.md"), encoding="utf-8") as f:
            return f.read()

    def test_markdown_variants(self):  # CAT-28
        demo, html = self.markdown("generators", "demo"), self.page("generators", "demo")
        self.assertTrue(demo.startswith("# demo\n\n> <script>alert(1)</script>\n\n- Latest version: 1.10.0, published 2026-10-09\n"))
        self.assertIn("\n- Built for (schema-checked): External Secrets Operator 2.11.0\n", demo)
        self.assertIn("\n- Page: https://kadet-hub.org/generators/demo/\n", demo)
        for block in ("entry-0", "verify-0"):  # the latest version's entry and command, as on the page
            text = code(re.search(rf'<pre id="{block}"><code>(.*?)</code></pre>', html, re.DOTALL).group(1))
            self.assertIn(f"\n```{'yaml' if block == 'entry-0' else 'sh'}\n{text}\n```\n", demo)
        self.assertIn(f"Relative links in the README resolve against https://github.com/example/demo/blob/{'c' * 40}/.\n\n" + README, demo)
        self.assertTrue(self.markdown("generators", "plain").startswith("# plain\n\n> Renders a [ConfigMap](x) ## Not a heading 31m*bold*\n"))
        self.assertEqual(self.markdown("generators", "old"), "# old\n\nNo listed version; every version is yanked:\n\n- 0.1.0: entry removed\n\n"
                                                             "Page: https://kadet-hub.org/generators/old/\n")
        with open(os.path.join(HERE, "site", "content", "guides", "writing-a-kapitan-generator.md"), encoding="utf-8") as f:
            body = f.read().split("---\n", 2)[2]
        self.assertEqual(self.markdown("guides", "writing-a-kapitan-generator"), f"# Writing a Kapitan generator\n\n{body.strip()}\n")
        for parts in ((), ("guides",), ("tags", "helm"), ("privacy",), ("kinds",), ("compatibility",)):
            self.assertFalse(os.path.exists(os.path.join(self.out, *parts, "index.md")), parts)
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            self.assertNotIn(".md<", f.read())

    def test_built_for(self):
        self.assertIn('Built for <span class="built-chip">External Secrets Operator 2.11.0</span></p>', self.card("demo"))
        html = self.page("generators", "demo")
        self.assertIn('<a href="https://github.com/external-secrets/external-secrets/tree/v2.11.0/config/crds/bases">External Secrets Operator 2.11.0</a>', html)
        older = html[html.index('id="v1.2.0"'):html.index('id="v1.0.0"')]
        self.assertIn("<dt>Built for (schema-checked)</dt><dd>not recorded</dd>", older)

    def test_compatibility_page(self):  # CAT-30, CAT-26, CAT-9
        page = self.page("compatibility")
        self.assertEqual(re.findall(r'<tr id="([^"]+)">', page), ["demo", "plain"])  # old has no listed version
        self.assertIn('<thead><tr><th scope="col">Generator</th><th scope="col">Kapitan declared</th><th scope="col">Kapitan checked</th>'
                      '<th scope="col">Backends checked</th><th scope="col">With --cache</th><th scope="col">krab</th>'
                      '<th scope="col">Built for (schema-checked)</th></tr></thead>', page)
        self.assertIn('<tr id="demo"><th scope="row"><a href="../generators/demo/#v1.10.0">demo</a> 1.10.0</th>'
                      '<td data-label="Kapitan declared">&gt;=0.36.3,&lt;0.37</td><td data-label="Kapitan checked">0.36.3</td>'
                      '<td data-label="Backends checked">reclass-rs, omegaconf</td><td data-label="With --cache">passed</td>'
                      '<td data-label="krab">compatible</td><td data-label="Built for (schema-checked)"><a href="https://github.com/'
                      'external-secrets/external-secrets/tree/v2.11.0/config/crds/bases">External Secrets Operator 2.11.0</a></td></tr>', page)
        plain = re.search(r'<tr id="plain">.*?</tr>', page).group(0)  # no scan, backends, krab or compatibility record
        self.assertEqual(re.findall(r'<td data-label="[^"]+">([^<]*)</td>', plain), [">=0.36.3,<0.37".replace(">", "&gt;").replace("<", "&lt;")]
                         + ["not recorded"] * 5)
        self.assertIn('<section class="prose-page prose wide">', page)  # .prose tables wrap
        with open(os.path.join(self.out, "style.css"), encoding="utf-8") as f:
            css = f.read()
        self.assertRegex(css, r"@media \(max-width: 60rem\) \{[^@]*\.compat tr, \.compat th, \.compat td \{ display: block; \}")
        self.assertRegex(css, r"\.compat td::before \{ content: attr\(data-label\)")
        for html in self.pages() + [page]:
            self.assertRegex(html, r'(?s)<nav id="site-nav">.*<a href="[./]*compatibility/">Compatibility</a>.*</nav>')
            self.assertRegex(html, r'(?s)<nav id="site-nav">.*<a href="[./]*recipes/">Recipes</a>.*</nav>')  # CAT-37
            self.assertRegex(html, r'(?s)<nav id="site-nav">.*<a href="[./]*playground/">Playground</a>.*</nav>')  # PG-4

    def test_playground_without_its_files(self):  # PG-13
        page = self.page("playground")
        self.assertIn("The playground is not part of this build of the site.", page)
        self.assertNotIn("playground.js", page)
        self.assertNotIn('id="pg-start"', page)

    def test_compatibility_facts_are_the_same_on_page_details_and_markdown(self):  # CAT-30, CAT-28
        def text(h):
            return _unescape(re.sub(r"<[^>]+>", "", h.replace("<br>", ", ")))
        facts = [("Kapitan declared", ">=0.36.3,<0.37"), ("Kapitan checked", "0.36.3"), ("Backends checked", "reclass-rs, omegaconf"),
                 ("With --cache", "passed"), ("krab", "compatible"), ("Built for (schema-checked)", "External Secrets Operator 2.11.0")]
        row = re.search(r'<tr id="demo">.*?</tr>', self.page("compatibility")).group(0)
        self.assertEqual([(k, text(v)) for k, v in re.findall(r'<td data-label="([^"]+)">(.*?)</td>', row)], facts)
        html = self.page("generators", "demo")
        latest = html[html.index('id="v1.10.0"'):html.index('id="v1.2.0"')]
        self.assertEqual([(k, text(v)) for k, v in re.findall(r"<dt>([^<]+)</dt><dd>(.*?)</dd>", latest)[:6]], facts)
        self.assertIn("".join(f"- {k}: {v}\n" for k, v in facts), self.markdown("generators", "demo"))
        older = html[html.index('id="v1.2.0"'):html.index('id="v1.0.0"')]
        for label in ("Kapitan checked", "Backends checked", "With --cache", "krab"):
            self.assertIn(f"<dt>{label}</dt><dd>not recorded</dd>", older)

    def test_tag_pages_feed_og_and_guides(self):
        page = self.page("tags", "helm")
        self.assertIn("Helm generators for Kapitan", page)
        self.assertIn('data-name="demo"', page)  # the card partial
        self.assertIn("No generator is tagged ci yet.", self.page("tags", "ci"))
        with open(os.path.join(self.out, "index.xml"), encoding="utf-8") as f:
            feed = f.read()
        self.assertTrue(feed.startswith('<?xml version="1.0" encoding="utf-8"?>'))
        __import__("xml.dom.minidom").dom.minidom.parseString(feed)
        self.assertLess(feed.index("demo 1.10.0"), feed.index("old 0.1.0 (yanked)") if "old 0.1.0" in feed else len(feed))
        self.assertIn("https://kadet-hub.org/generators/demo/#v1.10.0", feed)
        for html in self.pages():
            self.assertIn('<meta property="og:image" content="https://kadet-hub.org/og.png">', html)
        self.assertTrue(os.path.isfile(os.path.join(self.out, "og.png")))
        guides = self.page("guides")
        for slug in ("writing-a-kapitan-generator", "generator-helm-or-jinja2", "supply-chain-security-for-kapitan-generators",
                     "checking-custom-resources-against-crds", "ingress-nginx-to-gateway-api", "how-kadet-hub-works",
                     "bitnami-chart-alternatives", "helm-alternatives-for-kubernetes", "talos-machine-config", "helm-vs-terraform", "argocd-vs-flux",
                     "patch-helm-chart"):
            self.assertIn(f"guides/{slug}/", guides)
            self.page("guides", slug)
        self.assertIn('<h2 id="generator-contract">Generator contract</h2>', self.page("guides", "writing-a-kapitan-generator"))  # CAT-24

    def test_recipes(self):  # CAT-37, CAT-37b
        index = self.page("recipes")
        self.assertEqual(sorted(re.findall(r'<li><a href="[./]*recipes/([^/]+)/">', index)), sorted(["cert-manager", "miniflux", "valkey", "mysql", "mongodb", "powerdns", "external-dns-powerdns", "kafka", "strimzi", "postgresql", "cnpg", "keycloak", "keycloak-operator", "rabbitmq", "rabbitmq-cluster-operator", "nextcloud", *(name for name, _ in NEW_RECIPES)]))
        self.assertIn("<title>Kubernetes recipes that replace Helm and Bitnami charts</title>", index)  # CAT-11a
        self.assertIn(" The files are read from kadet-hub/recipes when the site is built.", index)
        chart = index
        self.assertRegex(chart, r'(?s)<h2>Rebuilt from a Helm chart, a release manifest or a Docker Compose file, or designed on an image</h2>.*recipes/cert-manager/">.*Proof level: <code>deploys</code>')
        self.assertRegex(chart, r'recipes/miniflux/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37e
        self.assertRegex(chart, r'recipes/valkey/">.*?Proof level: <code>deploys</code>')  # CAT-38a: same URL, now a chart recipe
        self.assertRegex(chart, r'recipes/mysql/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37f
        self.assertRegex(chart, r'recipes/mongodb/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37f
        self.assertRegex(chart, r'recipes/powerdns/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37f
        self.assertRegex(chart, r'recipes/external-dns-powerdns/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-38a: same URL, now a chart recipe
        self.assertRegex(chart, r'recipes/kafka/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37f, CAT-38a
        self.assertRegex(chart, r'recipes/strimzi/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37c
        self.assertRegex(chart, r'recipes/postgresql/">.*?Proof level: <code>deploys</code>')  # CAT-38a: same URL, now a chart recipe
        self.assertRegex(chart, r'recipes/cnpg/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37c
        self.assertRegex(chart, r'recipes/keycloak/">.*?Proof level: <code>deploys</code>')  # CAT-37f, CAT-38a: same URL, now a chart recipe
        self.assertRegex(chart, r'recipes/keycloak-operator/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37c
        self.assertRegex(chart, r'recipes/rabbitmq/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37f, CAT-38a
        self.assertRegex(chart, r'recipes/rabbitmq-cluster-operator/">.*?Proof level: <code>deploys</code></p></li>')  # CAT-37g
        self.assertIn('href="../guides/bitnami-chart-alternatives/">Bitnami chart alternatives</a> lists', index)  # CAT-11f: one page per query
        page = self.page("recipes", "postgresql")
        self.assertIn("<title>PostgreSQL on Kubernetes: CloudNativePG clusters from Kapitan</title>", page)  # no room for the suffix
        self.assertIn('<meta name="description" content="Bitnami postgresql Helm chart alternative: Kapitan', page)
        self.assertNotIn("without Bitnami", page)
        self.assertIn("<h2 id=\"s-replaces\">Replaces</h2>\n<p>This recipe replaces the <code>postgresql</code> recipe of kadet-hub/examples.", page)
        self.assertIn("<title>CloudNativePG on Kubernetes: the operator from Kapitan classes</title>", self.page("recipes", "cnpg"))  # no room for the suffix
        self.assertIn("<title>MongoDB on Kubernetes with Community Server, as a Kapitan class</title>", self.page("recipes", "mongodb"))  # no room for the suffix
        self.assertIn("<title>PowerDNS on Kubernetes, the Authoritative Server in Kapitan</title>", self.page("recipes", "powerdns"))  # no room for the suffix
        self.assertIn("<title>external-dns and PowerDNS on Kubernetes as one Kapitan recipe</title>", self.page("recipes", "external-dns-powerdns"))  # no room for the suffix
        self.assertIn("<title>Kafka on Kubernetes in KRaft mode under Strimzi · kadet-hub</title>", self.page("recipes", "kafka"))
        self.assertIn("<title>Strimzi on Kubernetes, its Kafka operator chart in Kapitan</title>", self.page("recipes", "strimzi"))  # no room for the suffix
        self.assertIn("<title>RabbitMQ on Kubernetes through the Cluster Operator and Kapitan</title>", self.page("recipes", "rabbitmq"))  # no room for the suffix
        self.assertIn("<title>RabbitMQ Cluster Operator on Kubernetes from its release manifest</title>", self.page("recipes", "rabbitmq-cluster-operator"))  # no room for the suffix
        page = self.page("recipes", "keycloak")
        self.assertIn("<title>Keycloak on Kubernetes run by the Keycloak Operator · kadet-hub</title>", page)
        self.assertIn('<meta name="description" content="Bitnami keycloak Helm chart alternative: Kapitan', page)
        self.assertNotIn("without Bitnami", page)
        self.assertIn("<title>Keycloak Operator on Kubernetes, its chart rebuilt for Kapitan</title>", self.page("recipes", "keycloak-operator"))  # no room for the suffix
        page = self.page("recipes", "nextcloud")
        self.assertIn("<title>Nextcloud on Kubernetes, its own Helm chart rebuilt in Kapitan</title>", page)  # no room for the suffix
        self.assertIn('<meta name="description" content="Nextcloud Helm chart alternative: Kapitan', page)
        self.assertFalse(os.path.exists(os.path.join(self.out, "recipes", "index.md")))
        guide = self.page("guides", "bitnami-chart-alternatives")
        for name in ["cert-manager", "valkey", "mysql", "mongodb", "external-dns-powerdns", "kafka", "postgresql", "keycloak", "rabbitmq",
                     "grafana", "loki", "kube-prometheus-stack-crds", "kube-prometheus-stack"]:
            self.assertIn(f'href="../../recipes/{name}/"', guide)
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            self.assertIn("https://kadet-hub.org/recipes/kafka/<", f.read())

    def test_recipe_sources_listed(self):  # CAT-37h
        index = self.page("recipes")

        def entry(name):
            return re.search(rf'<li><a href="[./]*recipes/{name}/">.*?</li>', index, re.DOTALL)[0]

        self.assertIn("<p>Source chart: <code>oci://quay.io/jetstack/charts/cert-manager:v1.21.2</code></p>", entry("cert-manager"))
        self.assertIn("<p>Source chart: <code>https://kubernetes-sigs.github.io/external-dns/external-dns:1.23.0</code></p>",
                      entry("external-dns-powerdns"))
        self.assertIn("<p>Source: Docker Compose file <code>miniflux/v2</code> (<code>contrib/docker-compose/basic.yml</code>)</p>", entry("miniflux"))
        self.assertIn("<p>Source: container image <code>container-registry.oracle.com/mysql/community-server:9.7.4</code></p>", entry("mysql"))
        self.assertIn("<p>Source: release manifest <code>rabbitmq/cluster-operator@v2.23.1</code> (<code>cluster-operator.yml</code>)</p>",
                      entry("rabbitmq-cluster-operator"))
        for name in ("miniflux", "mysql", "rabbitmq-cluster-operator"):  # CAT-37e, CAT-37f, CAT-37g
            self.assertNotIn("chart", entry(name).split("<p>Source")[1])
        self.assertEqual(len(re.findall(r"<p>Source", index)), len(re.findall(r'<li><a href="[./]*recipes/', index)))
        self.assertNotIn("sha256:", index)
        self.assertNotIn("2" * 40, index)

    def test_recipe_finder(self):  # CAT-37i
        index = self.page("recipes")
        find = re.search(r'<div class="recipe-find" role="search" hidden>.*?</div>', index, re.DOTALL)[0]
        self.assertIn('<label for="recipe-search">Find a recipe by Helm chart, image or app</label>', find)
        self.assertRegex(find, r'<input id="recipe-search" type="search" [^>]*autocomplete="off"')
        self.assertIn('<p id="recipe-result" class="result" aria-live="polite"></p>', find)
        self.assertLess(index.index('class="recipe-find"'), index.index('<ul class="guide-list columns">'))
        empty = re.search(r'<p id="recipe-empty" class="empty" hidden>.*?</p>', index, re.DOTALL)[0]
        self.assertIn('<button type="button" id="recipe-reset" class="link">Show all</button>', empty)
        for href in ("../guides/bitnami-chart-alternatives/", "../wanted/#recipes",
                     f"https://github.com/{OWNER}/recipes/issues/new?template=recipe-request.yml"):  # CAT-41
            self.assertIn(f'href="{href}"', empty)
        self.assertIn('<link rel="canonical" href="https://kadet-hub.org/recipes/">', index)  # CAT-11: ?q= shares it
        with open(os.path.join(self.out, "site.js"), encoding="utf-8") as f:
            self.assertIn('document.getElementById("recipe-search")', f.read())

    def test_http_chart_recipe(self):  # CAT-37c
        page = self.page("recipes", "external-dns-powerdns")
        self.assertIn(f"<li>Source chart: <code>{HTTP_CHART_SOURCE}</code></li>", page)
        self.assertIn("<li><a href=\"../../glossary/#proof-level\">Proof level</a>: <code>deploys</code>, compared with the chart by the kadet-hub/recipes CI</li>", page)
        fetch = code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', page, re.DOTALL).group(1))
        self.assertEqual(re.findall(r"        subdir: (\S+)\n", fetch), ["external-dns-powerdns", "powerdns"])  # the recipe it includes, REC-16
        self.assertEqual(re.findall(r"output_path: inventory/classes/recipes/(\S+)", fetch), ["external-dns-powerdns", "powerdns"])
        self.assertEqual(fetch.count(f"ref: {CHART_RECIPE_SHA}\n"), 2)
        self.assertIn(f"- Source chart: {HTTP_CHART_SOURCE}\n", self.markdown("recipes", "external-dns-powerdns"))

    def test_recipe_prerequisite(self):  # CAT-37c
        page = self.page("recipes", "kafka")
        self.assertIn('<li>Prerequisites, installed once per cluster before the recipe: <a href="../../recipes/strimzi/"><code>strimzi</code></a></li>', page)
        self.assertRegex(page, r"(?s)Proof level</a>: .*Prerequisites, .*<li>Generators: ")
        fetch = code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', page, re.DOTALL).group(1))
        self.assertEqual(re.findall(r"        subdir: (\S+)\n", fetch), ["kafka"])  # strimzi has its own target and page
        self.assertIn("\n- Prerequisites, installed once per cluster before the recipe: strimzi\n- Generators: ", self.markdown("recipes", "kafka"))
        self.assertIn('<li>Prerequisites, installed once per cluster before the recipe: <a href="../../recipes/cnpg/"><code>cnpg</code></a></li>',
                      self.page("recipes", "postgresql"))
        self.assertNotIn("Prerequisites", self.page("recipes", "strimzi"))
        self.assertNotIn("Prerequisites", self.page("recipes", "cnpg"))
        both = ("Prerequisites, installed once per cluster before the recipe: ", "rabbitmq-cluster-operator", "cert-manager")  # the operator's own prerequisite follows it
        self.assertIn(f'<li>{both[0]}<a href="../../recipes/{both[1]}/"><code>{both[1]}</code></a>, <a href="../../recipes/{both[2]}/"><code>{both[2]}</code></a></li>',
                      self.page("recipes", "rabbitmq"))
        self.assertIn(f"\n- {both[0]}{both[1]}, {both[2]}\n- Generators: ", self.markdown("recipes", "rabbitmq"))
        self.assertIn(f'<li>{both[0]}<a href="../../recipes/{both[2]}/"><code>{both[2]}</code></a></li>', self.page("recipes", "rabbitmq-cluster-operator"))
        self.assertNotIn("Prerequisites", self.markdown("recipes", "mysql"))
        keycloak = self.page("recipes", "keycloak")  # cnpg is required by the included postgresql
        links = ", ".join(f'<a href="../../recipes/{n}/"><code>{n}</code></a>' for n in ("keycloak-operator", "cert-manager", "cnpg"))
        self.assertIn(f"<li>{both[0]}{links}</li>", keycloak)
        fetch = code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', keycloak, re.DOTALL).group(1))
        self.assertEqual(re.findall(r"        subdir: (\S+)\n", fetch), ["keycloak", "postgresql"])
        self.assertIn(f"\n- {both[0]}keycloak-operator, cert-manager, cnpg\n- Generators: ", self.markdown("recipes", "keycloak"))
        self.assertNotIn("Prerequisites", self.page("recipes", "keycloak-operator"))

    def test_release_manifest_recipe(self):  # CAT-37g
        page = self.page("recipes", "rabbitmq-cluster-operator")
        self.assertIn(f'<li>Source: release manifest <a href="{RABBITMQ_MANIFEST}"><code>rabbitmq/cluster-operator@v2.23.1</code></a> '
                      f'(<code>cluster-operator.yml</code>), <code>sha256:{"7" * 64}</code></li>', page)
        self.assertIn("<li><a href=\"../../glossary/#proof-level\">Proof level</a>: <code>deploys</code>, compared with the manifest by the kadet-hub/recipes CI</li>", page)
        self.assertNotIn("Source chart", page)
        self.assertNotIn("compared with the chart", page)
        self.assertIn(f"\n- Source: release manifest rabbitmq/cluster-operator@v2.23.1 (cluster-operator.yml), sha256:{'7' * 64}: {RABBITMQ_MANIFEST}\n"
                      "- Proof level: deploys, compared with the manifest by the kadet-hub/recipes CI\n", self.markdown("recipes", "rabbitmq-cluster-operator"))

    def test_chart_recipe(self):  # CAT-37c
        page = self.page("recipes", "cert-manager")
        self.assertIn("<title>cert-manager on Kubernetes, matched to its chart object by object</title>", page)  # no room for the suffix
        self.assertIn('<p class="lead">The controller and the webhook, rendered by the kadet-hub <code>kubernetes</code> generator. Derived from the chart.</p>', page)
        self.assertIn(f"<li>Source chart: <code>oci://quay.io/jetstack/charts/cert-manager:v1.21.2@sha256:{'c' * 64}</code></li>", page)
        self.assertIn("<li><a href=\"../../glossary/#proof-level\">Proof level</a>: <code>deploys</code>, compared with the chart by the kadet-hub/recipes CI</li>", page)
        self.assertIn(f'<li>Generators: <a href="../../generators/kubernetes/#v1.7.0">kubernetes 1.7.0</a> '
                      f'<code class="digest sha"><span>sha256:{"d" * 32}</span><span>{"d" * 32}</span></code></li>', page)
        self.assertIn("<li><code>recipes.cert-manager.controller</code> (<code>controller.yml</code>): <code>cert-manager</code></li>", page)
        self.assertIn("<li><code>recipes.cert-manager.webhook</code> (<code>webhook.yml</code>): <code>cert-manager-webhook</code></li>", page)
        self.assertIn("<li><code>recipes.cert-manager.crds</code> (<code>crds.yml</code>), an option</li>", page)
        self.assertEqual(code(re.search(r'<pre id="include"><code>(.*?)</code></pre>', page, re.DOTALL).group(1)),
                         "classes:\n  - recipes.cert-manager\n  - recipes.cert-manager.crds   # the chart's crds.enabled")
        fetch = code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', page, re.DOTALL).group(1))
        self.assertIn(f"      - type: git\n        source: https://github.com/{OWNER}/recipes.git\n        ref: {CHART_RECIPE_SHA}\n"
                      "        subdir: cert-manager\n        output_path: inventory/classes/recipes/cert-manager", fetch)
        self.assertEqual(code(re.search(r'<pre id="commands"><code>(.*?)</code></pre>', page, re.DOTALL).group(1)),
                         "kapitan compile --inventory-path fetch --fetch --output-path .\nkapitan compile --fetch")
        self.assertIn(f'<a href="https://github.com/{OWNER}/recipes#using-a-recipe">Using a recipe</a>', page)
        self.assertEqual([h for h in re.findall(r'<h2 id="(?:s-[^"]+|startupapicheck-hook)">([^<]+)</h2>', page) if h != "Used in stacks"],  # CAT-48 follows the real posts' dates; Stacks tests it
                         ["What it deploys", "Required parameters", "Include", "Fetching it", "Settings", "Left out", "Renamed RBAC objects", "Proof"])
        self.assertIn("<h2 id=\"s-required-parameters\">Required parameters</h2>\n<p>No parameter has to be set.</p>", page)
        self.assertIn("<td><code>replicaCount</code></td>", page)  # rendered from the README
        self.assertIn("<td><code>cert-manager:leaderelection</code></td>", page)
        self.assertNotIn("alert(8)</script>", page)  # raw HTML is dropped
        self.assertNotIn("Not tested.", page)
        self.assertIn(f'<a href="https://github.com/{OWNER}/recipes/tree/{CHART_RECIPE_SHA}/cert-manager" data-goatcounter-click="source-repo/recipes/cert-manager">kadet-hub/recipes</a>', page)
        self.assertNotIn("Bitnami", page.split("<main")[1])
        md = self.markdown("recipes", "cert-manager")
        self.assertTrue(md.startswith("# cert-manager on Kubernetes, matched to its chart object by object\n\n> The controller and the webhook, rendered by the kadet-hub `kubernetes` generator."))
        self.assertIn(f"\n- Generators: kubernetes 1.7.0 (sha256:{'d' * 64})\n", md)
        self.assertIn("\n- Option recipes.cert-manager.crds (crds.yml)\n", md)
        self.assertIn(f"ref: {CHART_RECIPE_SHA}\n", md)
        self.assertIn("\n## Required parameters\n\nNo parameter has to be set.\n\n## Include\n", md)
        self.assertIn("\n## Settings\n\n| Chart value | Inventory |\n", md)
        self.assertIn("\n## Proof\n\n`check cert-manager --level deploys` on kind.\n", md)
        self.assertNotIn("## Replaces", md)
        page = self.page("recipes", "valkey")  # Replaces after the source and the level
        self.assertIn("<title>Valkey (Redis) on Kubernetes, the BSD-licensed fork in Kapitan</title>", page)  # no room for the suffix
        self.assertIn("<h2 id=\"s-replaces\">Replaces</h2>\n<p>This recipe replaces the <code>valkey</code> recipe of kadet-hub/examples.", page)
        self.assertIn("<td>StatefulSet <code>valkey</code></td>", page)
        self.assertNotIn("alert(9)</script>", page)
        self.assertRegex(page, r"(?s)Proof level</a>: .*</ul>\n<h2 id=\"s-replaces\">Replaces</h2>.*<h2 id=\"s-what-it-deploys\">What it deploys</h2>")
        md = self.markdown("recipes", "valkey")
        self.assertRegex(md, r"\n- Page: \S+\n\n## Replaces\n\nThis recipe replaces the `valkey` recipe of kadet-hub/examples\..*\n\n"
                             r"\| kadet-hub/examples \| This recipe \|\n\|---\|---\|\n\| StatefulSet `valkey` \| Deployment `valkey` \|\n\n## Required parameters\n")

    def test_recipe_fixed_anchor(self):  # CAT-37j
        page = self.page("recipes", "cert-manager")
        self.assertIn('<h2 id="startupapicheck-hook">Left out</h2>', page)  # the README's anchor, the heading without it
        self.assertIn('<a href="#startupapicheck-hook">Left out</a>', page)  # "On this page" follows it
        self.assertNotIn("{#", page)
        self.assertNotIn('id="s-left-out"', page)
        self.assertIn("cert-manager-startupapicheck", page)  # still matched as "Left out" (CAT-37c)
        self.assertIn('<h2 id="s-settings">Settings</h2>', page)  # a heading without an anchor keeps s-<heading>
        self.assertIn('<a href="#s-settings">Settings</a>', page)
        md = self.markdown("recipes", "cert-manager")  # CAT-28: the Markdown variant shows the heading without the anchor
        self.assertIn("\n## Left out\n", md)
        self.assertNotIn("{#", md)

    def test_compose_recipe(self):  # CAT-37e
        page = self.page("recipes", "miniflux")
        self.assertIn("<title>Miniflux on Kubernetes, migrated from Docker Compose by Kapitan</title>", page)  # no room for the suffix
        self.assertIn(f'<li>Source: Docker Compose file <a href="{COMPOSE_SOURCE}"><code>miniflux/v2@{"2" * 40}</code></a> '
                      f"(<code>contrib/docker-compose/basic.yml</code>), <code>sha256:{'f' * 64}</code></li>", page)
        self.assertIn("<li><a href=\"../../glossary/#proof-level\">Proof level</a>: <code>deploys</code>, deployed on kind and smoke tested by the kadet-hub/recipes CI</li>", page)
        self.assertNotIn("Source chart", page)
        self.assertNotIn("compared with", page)
        self.assertIn("<li><code>recipes.miniflux.db</code> (<code>db.yml</code>): <code>miniflux-db</code></li>", page)
        self.assertEqual([h for h in re.findall(r'<h2 id="s-[^"]+">([^<]+)</h2>', page) if h != "Used in stacks"],  # CAT-48 follows the real posts' dates; Stacks tests it
                         ["What it deploys", "Required parameters", "Include", "Fetching it", "Settings", "Mapping", "Proof"])
        self.assertIn("<h2 id=\"s-required-parameters\">Required parameters</h2>\n<p>The password must be set as a ref. Without it the compile stops with\n"
                      "<code>Interpolation key 'applications.miniflux.admin.password' not found</code>.</p>", page)
        self.assertIn("        password: <ref>", code(re.search(r'<pre id="include"><code>(.*?)</code></pre>', page, re.DOTALL).group(1)))
        self.assertIn("<td>service <code>db</code></td>", page)
        self.assertIn("        subdir: miniflux\n", code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', page, re.DOTALL).group(1)))
        md = self.markdown("recipes", "miniflux")
        self.assertIn(f"\n- Source: Docker Compose file miniflux/v2@{'2' * 40} (contrib/docker-compose/basic.yml), sha256:{'f' * 64}: {COMPOSE_SOURCE}\n"
                      "- Proof level: deploys, deployed on kind and smoke tested by the kadet-hub/recipes CI\n- Generators: kubernetes 1.7.0", md)
        self.assertIn("\n## Mapping\n\n| Compose | Recipe |\n", md)
        self.assertIn("\n## Required parameters\n\nThe password must be set as a ref.", md)
        self.assertNotIn("compared with", md)

    def test_designed_recipe(self):  # CAT-37f
        page = self.page("recipes", "mysql")
        self.assertIn("<title>MySQL on Kubernetes from Oracle&#39;s Community Server image</title>", page)  # no room for the suffix
        self.assertIn(f"<li>Source: container image <code>{DESIGN_SOURCE}</code>, recipe designed in kadet-hub</li>", page)
        self.assertIn("<li><a href=\"../../glossary/#proof-level\">Proof level</a>: <code>deploys</code>, deployed on kind and smoke tested by the kadet-hub/recipes CI</li>", page)
        self.assertNotIn("Source chart", page)
        self.assertNotIn("compared with", page)
        self.assertIn("<li><code>recipes.mysql.mysql</code> (<code>mysql.yml</code>): <code>mysql</code></li>", page)
        self.assertEqual(re.findall(r'<h2 id="s-[^"]+">([^<]+)</h2>', page),
                         ["Replaces", "What it deploys", "Required parameters", "Include", "Fetching it", "Settings", "Proof"])
        self.assertIn("        subdir: mysql\n", code(re.search(r'<pre id="fetch"><code>(.*?)</code></pre>', page, re.DOTALL).group(1)))
        md = self.markdown("recipes", "mysql")
        self.assertIn(f"\n- Source: container image {DESIGN_SOURCE}, recipe designed in kadet-hub\n"
                      "- Proof level: deploys, deployed on kind and smoke tested by the kadet-hub/recipes CI\n- Generators: kubernetes 1.7.0", md)
        self.assertNotIn("compared with", md)
        self.assertIn(f"<li>Source: container image <code>docker.io/mongodb/mongodb-community-server:9.0.4-ubi9-slim@sha256:{'e' * 64}</code>,"
                      " recipe designed in kadet-hub</li>", self.page("recipes", "mongodb"))
        powerdns = self.page("recipes", "powerdns")
        self.assertIn(f"<li>Source: container image <code>{POWERDNS_SOURCE}</code>, recipe designed in kadet-hub</li>", powerdns)
        self.assertIn("PowerDNS part of the <code>external-dns-powerdns</code> recipe of kadet-hub/examples", powerdns)
        self.assertNotIn("compared with", powerdns)
        kafka = self.page("recipes", "kafka")
        self.assertIn(f"<li>Source: container image <code>{KAFKA_SOURCE}</code>, recipe designed in kadet-hub</li>", kafka)
        self.assertIn("<h2 id=\"s-replaces\">Replaces</h2>\n<p>This recipe replaces the <code>kafka</code> recipe of kadet-hub/examples.", kafka)
        self.assertNotIn("compared with", kafka)
        self.assertNotIn("without Bitnami", kafka)
        rabbitmq = self.page("recipes", "rabbitmq")
        self.assertIn(f"<li>Source: container image <code>{RABBITMQ_SOURCE}</code>, recipe designed in kadet-hub</li>", rabbitmq)
        self.assertIn("<h2 id=\"s-replaces\">Replaces</h2>\n<p>This recipe replaces the <code>rabbitmq</code> recipe of kadet-hub/examples.", rabbitmq)
        self.assertNotIn("without Bitnami", rabbitmq)
        keycloak = self.page("recipes", "keycloak")
        self.assertIn(f"<li>Source: container image <code>{KEYCLOAK_SOURCE}</code>, recipe designed in kadet-hub</li>", keycloak)
        self.assertIn("<h2 id=\"s-replaces\">Replaces</h2>\n<p>This recipe replaces the <code>keycloak</code> recipe of kadet-hub/examples.", keycloak)
        self.assertNotIn("without Bitnami", keycloak)

    def test_recipe_file_missing_fails_the_build(self):  # CAT-37a, CAT-37c, CAT-37e
        for missing, error in (("webhook.yml", "classes/recipes/cert-manager/webhook.yml missing"),
                               ("crds.yml", "classes/recipes/cert-manager/crds.yml missing"),
                               ("Level", "README.md has no Level:"), ("Source", "README.md has no Source:"),
                               ("Required", 'README.md has no section "Required parameters"')):
            with self.subTest(missing), tempfile.TemporaryDirectory() as tmp:
                recipes = os.path.join(tmp, "recipes")
                recipe_classes(os.path.join(recipes, "inventory", "classes"))
                path = os.path.join(recipes, "inventory", "classes", "recipes", "cert-manager", missing)
                if missing in ("Level", "Source", "Required"):
                    path = os.path.join(os.path.dirname(path), "README.md")
                    with open(path, "w", encoding="utf-8") as f:  # Source: a compose file not pinned to a commit
                        f.write(CHART_RECIPE_FILES["README.md"].replace("Level: `deploys`", "Level: deploys") if missing == "Level" else
                                CHART_RECIPE_FILES["README.md"].replace("## Required parameters", "## Required") if missing == "Required" else
                                CHART_RECIPE_FILES["README.md"].replace("oci://quay.io/jetstack/charts/cert-manager:v1.21.2",
                                                                        "https://github.com/miniflux/v2/blob/main/basic.yml"))
                else:
                    os.remove(path)
                with self.assertRaises(subprocess.CalledProcessError) as failed:
                    build({"serial": 1, "generators": {}}, tmp, recipes=recipes, capture=True)
                self.assertIn(error, failed.exception.stderr)

    def test_build_reads_versions_in_parallel(self):  # CAT-23a: the online build against a site that serves empty files with status 200
        shims = {"curl": 'while (($#)); do case $1 in -o) out=$2; shift;; https://*) url=$1;; esac; shift; done\n'
                         'case $url in\n'
                         '  https://raw.githubusercontent.com/*/recipes/*/*) cp "$RECIPES/inventory/classes/recipes/${url#https://raw.githubusercontent.com/*/recipes/*/}" "$out";;\n'
                         '  */catalog.json) cp "$PREVIOUS" "$out";;\n'
                         '  */generators/*) : >"$out";;\n'
                         '  *) exit 22;;\n'
                         'esac\n',
                 # An attestation is only read while a second one is being read, else it fails after 10 seconds.
                 "gh": '[[ $1 == attestation ]] || exit 1\n'
                       'mktemp "$CALLS/XXXXXX" >/dev/null\n'
                       'for _ in {1..100}; do (($(find "$CALLS" -type f | wc -l) > 1)) && break; sleep 0.1; done\n'
                       '(($(find "$CALLS" -type f | wc -l) > 1)) || exit 1\n'
                       'case $* in\n'
                       '  *output-diff/v1*) printf \'{"diff": "+attested\\\\n"}\';;\n'
                       '  *spdx.dev*) echo \'{"spdxVersion": "SPDX-2.3"}\';;\n'
                       '  *) exit 1;;\n'
                       'esac\n',
                 "git": 'printf "%s\\trefs/heads/main\\n" "$RECIPES_SHA"\n',
                 "oras": "exit 1\n"}
        versions = {"1.0.0": "a", "1.1.0": "b"}
        want = hashlib.sha256(b"+attested\n").hexdigest()
        index = {"serial": 1, "generators": {"demo": {v: dict(record(d), output_diff={"base": None, "files": 1, "hunks": 1, "sha256": want}) for v, d in versions.items()}}}
        previous = {"generators": [{"name": "demo", "versions": [{"version": v, "digest": "sha256:" + d * 64, "rekor": f"4{i}", "sbom": True}
                                                                for i, (v, d) in enumerate(versions.items())]}]}
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("bin", "calls"):
                os.mkdir(os.path.join(tmp, name))
            for name, script in shims.items():
                with open(os.path.join(tmp, "bin", name), "w", encoding="utf-8") as f:
                    f.write("#!/usr/bin/env bash\n" + script)
                os.chmod(os.path.join(tmp, "bin", name), 0o755)
            recipes = os.path.join(tmp, "recipes")
            recipe_classes(os.path.join(recipes, "inventory", "classes"))
            for name, data in (("index.json", index), ("previous.json", previous)):
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as f:
                    json.dump(data, f)
            env = dict(os.environ, OWNER=OWNER, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], RECIPES=recipes,
                       RECIPES_SHA=CHART_RECIPE_SHA, PREVIOUS=os.path.join(tmp, "previous.json"), CALLS=os.path.join(tmp, "calls"))
            env.pop("CATALOG_OFFLINE", None)
            p = subprocess.run([os.path.join(HERE, "build"), os.path.join(tmp, "index.json"), os.path.join(tmp, "out")], env=env, capture_output=True, text=True, check=False)
            self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            for version in versions:
                for suffix, text in (("output.diff", "+attested\n"), ("spdx.json", '{"spdxVersion": "SPDX-2.3"}\n')):
                    with open(os.path.join(tmp, "out", "generators", "demo", f"{version}.{suffix}"), encoding="utf-8") as f:
                        self.assertEqual(f.read(), text)
                self.assertIn(f"demo {version}: SBOM not reusable from the site, read from its attestation\n", p.stdout)
                self.assertIn(f"demo {version}: output diff not reusable from the site, read from its attestation\n", p.stdout)
            with open(os.path.join(tmp, "out", "catalog.json"), encoding="utf-8") as f:
                demo = json.load(f)["generators"][0]
            self.assertEqual({v["version"]: str(v["rekor"]) for v in demo["versions"]}, {"1.0.0": "40", "1.1.0": "41"})

    def test_build_fetches_recipes_at_main(self):  # CAT-37a: the online build with curl, git and gh faked
        shims = {"curl": 'while (($#)); do case $1 in -o) out=$2; shift;; https://*) url=$1;; esac; shift; done\n'
                         'echo "$url" >>"$CURL_LOG"\n'
                         'case $url in\n'
                         '  https://raw.githubusercontent.com/*/recipes/*/*) cp "$RECIPES/inventory/classes/recipes/${url#https://raw.githubusercontent.com/*/recipes/*/}" "$out";;\n'
                         '  *) exit 22;;\n'
                         'esac\n',
                 "git": 'printf "%s\\trefs/heads/main\\n" "$RECIPES_SHA"\n',
                 "gh": "exit 1\n"}
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "bin"))
            for name, script in shims.items():
                with open(os.path.join(tmp, "bin", name), "w", encoding="utf-8") as f:
                    f.write("#!/usr/bin/env bash\n" + script)
                os.chmod(os.path.join(tmp, "bin", name), 0o755)
            recipes, log = os.path.join(tmp, "recipes"), os.path.join(tmp, "curl.log")
            recipe_classes(os.path.join(recipes, "inventory", "classes"))
            with open(os.path.join(tmp, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"serial": 1, "generators": {}}, f)
            env = dict(os.environ, OWNER=OWNER, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], CURL_LOG=log, RECIPES=recipes, RECIPES_SHA=CHART_RECIPE_SHA)
            env.pop("CATALOG_OFFLINE", None)
            subprocess.run([os.path.join(HERE, "build"), os.path.join(tmp, "index.json"), os.path.join(tmp, "out")], env=env, check=True, capture_output=True)
            with open(log, encoding="utf-8") as f:
                urls = f.read()
            self.assertIn(f"/{OWNER}/recipes/{CHART_RECIPE_SHA}/keycloak/README.md\n", urls)
            self.assertNotIn("/examples/", urls)

    def test_blog(self):  # CAT-36
        slug = "kapitan-generators-as-supply-chain-artifacts"
        blog = self.page("blog")
        self.assertIn(f'<a href="../blog/{slug}/">Kapitan generators as supply-chain artifacts</a> <time datetime="2026-10-17">', blog)
        self.assertIn('<link rel="alternate" type="application/atom+xml" title="kadet-hub blog" href="../blog/index.xml">', blog)
        self.assertIn("<title>Kapitan on Kubernetes: a first platform from four generators</title>", self.page("guides", "first-platform"))  # CAT-11a
        post = self.page("blog", slug)
        self.assertIn('<time datetime="2026-10-17">17 October 2026</time>', post)
        self.assertIn('<a href="../../guides/checking-custom-resources-against-crds/">', post)  # internal, so no rel=nofollow
        self.assertNotIn('<link rel="alternate" type="application/atom+xml" title="kadet-hub blog"', self.page("guides"))
        self.assertTrue(self.markdown("blog", slug).startswith("# Kapitan generators as supply-chain artifacts\n\n[Kapitan](/glossary/#kapitan)'s [kadet](/glossary/#kadet)"))
        with open(os.path.join(self.out, "blog", "index.xml"), encoding="utf-8") as f:
            feed = __import__("xml.dom.minidom").dom.minidom.parseString(f.read())
        self.assertIn(f"https://kadet-hub.org/blog/{slug}/", [e.getElementsByTagName("id")[0].firstChild.data for e in feed.getElementsByTagName("entry")])
        with open(os.path.join(self.out, "index.xml"), encoding="utf-8") as f:
            self.assertNotIn("/blog/", f.read())  # the release feed stays as it is
        self.assertIn('href="../blog/"', self.page("guides"))

    def test_blog_post_page(self):  # CAT-36a
        post = self.page("blog", "kapitan-generators-as-supply-chain-artifacts")
        self.assertRegex(post, r'<p class="byline">By <a href="https://github.com/[^"]+">kadet-hub maintainers</a> · Published <time datetime="2026-10-17">17 October 2026</time> · Updated <time datetime="\d{4}-\d{2}-\d{2}">\d+ \w+ \d{4}</time> · \d+ min read</p>')
        self.assertIn('<meta property="og:type" content="article">', post)
        ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', post, re.DOTALL)]
        self.assertEqual([(b["@type"], b["datePublished"], b["author"]["@type"]) for b in ld], [("BlogPosting", "2026-10-17T00:00:00Z", "Organization")])
        self.assertIn('<h2 id="what-a-version-goes-through">What a version goes through <a class="anchor" href="#what-a-version-goes-through" aria-label="Link to What a version goes through"></a></h2>', post)  # "#" only from CSS
        self.assertIn('/registry/blob/main/catalog/site/content/blog/kapitan-generators-as-supply-chain-artifacts.md">Edit this post</a>', post)
        foot = post[post.index('<footer class="post-foot">'):post.index('<footer class="site">')]
        self.assertRegex(foot[foot.index('class="share"'):], f'<p>[^<]*<a href="https://github.com/{OWNER}/registry">[^<]+</a>[^<]*</p>')  # CAT-57a
        self.assertNotIn('class="anchor"', self.page("guides", "writing-a-kapitan-generator"))
        self.assertIn('<meta property="og:type" content="website">', self.page("blog"))
        with tempfile.TemporaryDirectory() as tmp:  # a second, longer post with code: copy button, contents, pager, related
            site = os.path.join(tmp, "site")
            shutil.copytree(os.path.join(HERE, "site"), site)
            body = "\n\n".join(f"## Part {i}\n\n" + "word " * 150 for i in range(6))
            with open(os.path.join(site, "content", "blog", "second.md"), "w", encoding="utf-8") as f:
                f.write("---\ntitle: A second post on the gate\ndate: 2000-01-01\nlastmod: 2000-01-03\ntopics: [gate]\n"
                        "description: A second post for the test of the post page, with code and enough words for contents.\n---\n\n"
                        f"{body}\n\n```bash\necho hi\n```\n")
            os.makedirs(os.path.join(site, "data"))
            shutil.copy(os.path.join(HERE, "..", "policy", "tags.yaml"), os.path.join(site, "data", "tags.yaml"))
            recipe_classes(os.path.join(site, "assets", "classes"))
            with open(os.path.join(site, "data", "catalog.json"), "w", encoding="utf-8") as f:
                json.dump(view(INDEX, OWNER, lambda _: None), f)
            subprocess.run(["hugo", "--quiet", "--source", site, "--destination", os.path.join(tmp, "out")], check=True)
            with open(os.path.join(tmp, "out", "blog", "second", "index.html"), encoding="utf-8") as f:
                second = f.read()
            with open(os.path.join(tmp, "out", "blog", "kapitan-generators-as-supply-chain-artifacts", "index.html"), encoding="utf-8") as f:
                first = f.read()
            with open(os.path.join(tmp, "out", "guides", "writing-a-kapitan-generator", "index.html"), encoding="utf-8") as f:
                guide = f.read()
        self.assertIn('· Updated <time datetime="2000-01-03">3 January 2000</time>', second)
        self.assertIn('<summary><h2 id="toc">On this page</h2></summary>', second)
        self.assertNotIn('id="toc"', first)  # under 800 words
        self.assertRegex(second, r'<div class="snippet"><div id="code-0"><div class="highlight"><pre[^>]*><code class="language-bash"')
        self.assertIn('data-copy="code-0"', second)
        self.assertNotIn('class="snippet"><div id="code-', guide)
        self.assertIn('<a rel="next" href="../../blog/', second)  # the oldest post has a newer one
        self.assertNotIn('rel="prev"', second.split('class="pager"')[1])
        self.assertIn('rel="prev"', first.split('class="pager"')[1])
        self.assertIn('<h2 id="related">Related posts</h2>', first)  # shares the topic gate

    def test_blog_tools(self):  # CAT-51, CAT-52
        tools = {}
        for path in sorted(glob.glob(os.path.join(CONTENT, "blog", "*.md"))):
            name = os.path.basename(path)[:-3]
            m = re.search(r"^tools: \[(.*)\]$", front_matter(path), re.MULTILINE)
            self.assertIsNotNone(m, f"{name}.md has no tools")
            tools[name] = m.group(1).split(", ")
            self.assertIn(len(tools[name]), (1, 2, 3), name)
            for tool in tools[name]:
                self.assertRegex(tool, r"^[A-Za-z0-9]+$", name)
                self.assertNotEqual(tool.lower(), "kapitan", name)
        atom = "{http://www.w3.org/2005/Atom}"
        published = 0
        for entry in ET.parse(os.path.join(self.out, "blog", "index.xml")).getroot().iter(f"{atom}entry"):
            name = entry.findtext(f"{atom}id").rstrip("/").rsplit("/", 1)[1]
            self.assertEqual([c.get("term") for c in entry.findall(f"{atom}category")], tools.get(name, []), name)  # a release post has none
            published += name in tools
        self.assertGreater(published, 0)

    def og_card(self, html, out):
        """CAT-58: checks the card a post page names and returns its URL."""
        meta = dict(re.findall(r'<meta (?:property|name)="((?:og|twitter):image[^"]*)" content="([^"]*)">', html))
        ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)]
        post = next(b for b in ld if b["@type"] == "BlogPosting")
        url = meta["og:image"]
        self.assertRegex(url, r"^https://kadet-hub\.org/og/[\w-]+\.png$")
        self.assertEqual([meta["og:image:width"], meta["og:image:height"], meta["twitter:image"], post["image"]], ["1200", "630", url, url])
        self.assertIn(post["headline"], _unescape(meta["og:image:alt"]))
        path = os.path.join(out, url.removeprefix("https://kadet-hub.org/"))
        self.assertLess(os.path.getsize(path), 300_000, url)
        width, height, bpp, rows = png_rows(path)
        self.assertEqual((width, height, rows[0][:3]), (1200, 630, bytes.fromhex("1c1b3a")), url)
        blank = rows[0][:bpp]
        for y, row in enumerate(rows):  # the outer 80 px, and below the third title line, above the tags
            edge = row if y < 80 or y >= 550 or 430 <= y < 510 else row[:80 * bpp] + row[1120 * bpp:]
            self.assertTrue(edge == blank * (len(edge) // bpp), f"{url}: text in row {y}")
        return url

    def test_post_cards(self):  # CAT-58
        urls = []
        for path in sorted(glob.glob(os.path.join(self.out, "blog", "*", "index.html"))):
            with open(path, encoding="utf-8") as f:
                html = f.read()
            if '<meta property="og:type" content="article">' in html:  # not the alias of a moved post
                urls.append(self.og_card(html, self.out))
        self.assertGreater(len(urls), 1)
        self.assertEqual(len(set(urls)), len(urls))  # each post its own
        for html in (*self.pages(), self.page("blog"), self.page("guides", "writing-a-kapitan-generator")):
            self.assertIn('<meta property="og:image" content="https://kadet-hub.org/og.png">', html)
            self.assertNotIn("twitter:image", html)
        with open(os.path.join(HERE, "site", "layouts", "_partials", "og-card.html"), encoding="utf-8") as f:
            colours = re.findall(r'"color" "(#[0-9a-f]{6})"', f.read())
        self.assertEqual(colours, [TOKENS["text-muted"][1], TOKENS["text"][1], TOKENS["accent"][1]])  # CAT-58a: the dark theme's tokens
        for colour in colours:
            self.assertGreaterEqual(contrast(colour, TOKENS["bg"][1]), 4.5, colour)
        long = ("title: A very long post title that keeps going well past the three lines the social card has room for, so it ends in an ellipsis\n"
                "date: 2000-01-02\ndescription: A post whose title and tools are longer than the card has room for, for the test of CAT-58.\n"
                "tools: [CloudNativePGOperatorForPostgreSQLClusters, ExternalSecretsOperatorWithVaultBackend, KubePrometheusStack]")
        with tempfile.TemporaryDirectory() as tmp:
            out, built = stack_build(tmp, {**dict.fromkeys(stack_posts()), "long": long})
            self.assertEqual(built.returncode, 0, built.stderr)
            with open(os.path.join(out, "blog", "long", "index.html"), encoding="utf-8") as f:
                self.og_card(f.read(), out)

    def test_card_lines_keep_a_long_last_word(self):  # CAT-58a
        adv = {"a": 500, " ": 250, "…": 1000, "wide": 500}  # at size 100 a line holds 10300 units
        with tempfile.TemporaryDirectory() as tmp:
            os.makedirs(os.path.join(tmp, "layouts", "_partials"))
            shutil.copy(os.path.join(HERE, "site", "layouts", "_partials", "og-lines.html"), os.path.join(tmp, "layouts", "_partials"))
            with open(os.path.join(tmp, "hugo.toml"), "w", encoding="utf-8") as f:
                f.write('disableKinds = ["page", "section", "taxonomy", "term", "rss", "sitemap", "404", "robotstxt"]\n')
            with open(os.path.join(tmp, "layouts", "home.html"), "w", encoding="utf-8") as f:
                f.write('{{ partial "og-lines.html" (dict "text" "aa ' + "a" * 20 + ' aa" "size" 100 "max" 2 "adv" ('
                        + json.dumps(json.dumps(adv)) + " | transform.Unmarshal)) }}")
            subprocess.run(["hugo", "--quiet", "--source", tmp, "--destination", os.path.join(tmp, "out")], check=True)
            with open(os.path.join(tmp, "out", "index.html"), encoding="utf-8") as f:
                self.assertEqual(f.read().strip(), "aa\n" + "a" * 20 + "…")  # the word stays, not a bare ellipsis

    def test_guides_and_recipes_dated(self):  # CAT-11g
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        added = added_dates(os.path.join(HERE, ".."))  # CAT-84: {} in a shallow clone, as CI's checkout is
        for name in sorted(MOVED_POSTS) if added else ():  # the post's date, not its move: git paired each move as a rename
            old = f"catalog/site/content/blog/{name}.md"
            gone = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "log", "-1", "--diff-filter=D", "--format=%H", "--", old], capture_output=True, text=True, check=True).stdout.strip()
            post = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "show", f"{gone}^:{old}"], capture_output=True, text=True, check=True).stdout
            self.assertEqual(added[f"guides/{name}.md"], re.search(r"(?m)^date: (\d{4}-\d{2}-\d{2})", post).group(1), name)
        for section in ("guides", "recipes"):
            names = sorted(f[:-3] for f in os.listdir(os.path.join(HERE, "site", "content", section)))
            for name in names:
                with open(os.path.join(HERE, "site", "content", section, name + ".md"), encoding="utf-8") as f:
                    day = re.search(r"^lastmod: (\d{4}-\d{2}-\d{2})$", f.read(), re.MULTILINE)
                self.assertTrue(day, name)
                ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page(section, name), re.DOTALL)]
                self.assertIn(("TechArticle", day.group(1)), [(b["@type"], b.get("dateModified")) for b in ld], name)
                self.assertRegex(sitemap, rf"/{section}/{name}/</loc>\s*<lastmod>{day.group(1)}")
                self.assert_dated(self.page(section, name), name, added.get(f"{section}/{name}.md"))
        with open(os.path.join(HERE, "site", "content", "quickstart.md"), encoding="utf-8") as f:  # the quickstart as a guide
            day = re.search(r"^lastmod: (\d{4}-\d{2}-\d{2})$", f.read(), re.MULTILINE).group(1)
        ld = [json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page("quickstart"), re.DOTALL)]
        self.assertIn(("TechArticle", day), [(b["@type"], b.get("dateModified")) for b in ld])
        self.assert_dated(self.page("quickstart"), "quickstart", added.get("quickstart.md"))
        titles = re.findall(r'<li><a href="[^"]*">([^<]*)</a>', self.page("guides"))
        self.assertEqual(titles, sorted(titles, key=str.lower))  # lastmod does not reorder the list

    def assert_dated(self, html, name, added):
        """CAT-84: the dates in JSON-LD, Open Graph and the byline; datePublished is the day the file was added, None without history."""
        art = next(json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL) if '"TechArticle"' in b)
        modified = art["dateModified"]
        published = min(added, modified) if added else None
        self.assertEqual(art.get("datePublished"), published, name)
        self.assertIn('<meta property="og:type" content="article">', html, name)
        meta = "".join(f'<meta property="article:{k}_time" content="{v}">\n' for k, v in (("published", published), ("modified", modified)) if v)
        self.assertIn(meta, html, name)
        byline = re.search(r'<p class="byline">(.*?)</p>', html).group(1)
        self.assertEqual(re.findall(r'<time datetime="([^"]+)">', byline), [d for d in dict.fromkeys((published, modified)) if d], name)

    def test_generator_dates(self):  # CAT-84
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        for name, versions in SITE_INDEX["generators"].items():
            code = next(json.loads(b) for b in re.findall(r'<script type="application/ld\+json">(.*?)</script>', self.page("generators", name), re.DOTALL)
                        if '"SoftwareSourceCode"' in b)
            lastmod = re.search(rf"/generators/{name}/</loc>\s*<lastmod>(\d{{4}}-\d{{2}}-\d{{2}})", sitemap).group(1)
            self.assertEqual((code["datePublished"], code["dateModified"]), (min(r["published"] for r in versions.values())[:10], lastmod), name)

    def test_titles(self):  # CAT-11j to CAT-11m
        pages, descriptions, queries, found = titles(), titles("description"), title_queries(), []
        by_title = {title: name for name, title in pages.items()}
        contrast = re.compile(r"\bwithout\b.*\bwith\b|\bnot with\b|,\s*not\b|\binstead of\b|\brather than\b|[\u2013\u2014]", re.IGNORECASE)
        found += [f"CAT-11j: {name}: {title}" for name, title in pages.items() if contrast.search(title)]
        lists = [name for name, title in pages.items() if re.search(r":\s[^:]*,[^:]*\b(and|or)\b", title)]
        if len(lists) > 3:
            found.append(f"CAT-11l: {len(lists)} titles end in a colon and a list: {', '.join(lists)}")
        lead = {}
        for title, qs in queries.items():
            if title not in by_title:
                found.append(f"CAT-11m: CAT-11f names {title!r}, which no page has")
            elif by_title[title].startswith("blog/"):  # a post names a query in its title or description
                if not any(joined(q) in joined(title) or joined(q) in joined(descriptions.get(by_title[title], "")) for q in qs):
                    found.append(f"CAT-11m: {by_title[title]}: neither title nor description contains one of {qs}")
                lead[title] = max(leads(title, q) for q in qs)
            elif not any(leads(title, q) for q in qs) and not compares(title):
                found.append(f"CAT-11m: {by_title[title]}: {title!r} leads with none of {qs}")
            else:
                lead[title] = max(leads(title, q) for q in qs)
        phrases = {}
        for name, title in pages.items():
            words = title_words(title)
            n = max(lead.get(title, 0), compares(title))
            if not n and name.startswith("recipes/") and "kubernetes" in words:  # CAT-37: the software on Kubernetes
                n = words.index("kubernetes") + 1
            words = ["_"] * bool(n) + words[n:]
            for phrase in set(zip(words, words[1:], words[2:])):
                phrases.setdefault(phrase, []).append(name)
        found += [f"CAT-11k: {' '.join(p)!r} in {len(names)} titles: {', '.join(names)}" for p, names in sorted(phrases.items()) if len(names) > 2]
        self.assertFalse(found, "\n" + "\n".join(found))

    def test_query_owners_linked(self):  # CAT-11o
        pages, descriptions, found = titles(), titles("description"), []
        by_title = {title: name for name, title in pages.items()}
        for queries, named, recipes in query_rows():
            owners = [by_title[t] for t in named if t in by_title] + recipes
            for name, title in pages.items():
                if name in owners or not name.startswith(("guides/", "blog/")):
                    continue
                text = joined(title) + " " + joined(descriptions.get(name, ""))
                hit = next((q for q in queries if len(q.split()) > 1 and joined(q) in text), None)  # a comma splits "postgres, redis, ... helm chart" into single words
                if not hit:
                    continue
                with open(os.path.join(CONTENT, name + ".md"), encoding="utf-8") as f:
                    body = f.read().split("\n---\n", 1)[1]
                if not any(f"](/{o}/" in body for o in owners):
                    found.append(f"CAT-11o: {name} names {hit!r} but links none of {owners}")
        self.assertFalse(found, "\n" + "\n".join(found))

    def test_moved_posts(self):  # CAT-36e to CAT-36g
        moved = {}
        for path in sorted(glob.glob(os.path.join(CONTENT, "guides", "*.md"))):
            front, name = front_matter(path), os.path.basename(path)[:-3]
            self.assertNotRegex(front, r"(?m)^date:", name)  # CAT-36e: lastmod only
            self.assertRegex(front, r"(?m)^layout: prose$", name)
            aliases = re.search(r"^aliases: \[(.*)\]$", front, re.MULTILINE)
            for alias in aliases.group(1).split(", ") if aliases else ():
                old = re.fullmatch(r"/blog/([a-z0-9-]+)/", alias).group(1)
                moved[old] = name
        self.assertLessEqual(MOVED_POSTS, set(moved))
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        with open(os.path.join(self.out, "blog", "index.xml"), encoding="utf-8") as f:
            feed = f.read()
        with open(os.path.join(self.out, "llms.txt"), encoding="utf-8") as f:
            llms = f.read()
        for old, name in moved.items():
            url = f"https://kadet-hub.org/guides/{name}/"
            self.assertFalse(os.path.exists(os.path.join(CONTENT, "blog", old + ".md")), old)
            page = self.page("blog", old)
            self.assertIn(f'<meta http-equiv="refresh" content="0; url={url}">', page)  # CAT-36f: instant, so permanent for Google
            self.assertIn(f'<link rel="canonical" href="{url}">', page)
            self.assertIn(f"<loc>{url}</loc>", sitemap)
            self.assertNotIn(f"/blog/{old}/", sitemap)
            self.assertNotIn(f"/blog/{old}/", feed)
            self.assertNotIn(f"/blog/{old}/", llms)
            variant = self.markdown("guides", name)
            self.assertTrue(variant.startswith("# "), name)  # CAT-28: the guide's Markdown variant
            heading = variant.split("\n", 1)[0]  # CAT-36f: the old variant links the guide and its variant, without its text
            self.assertEqual(self.markdown("blog", old), f"{heading}\n\nThis page moved to <{url}>. Its Markdown variant is at <{url}index.md>.\n")
        sources = glob.glob(os.path.join(CONTENT, "**", "*.md"), recursive=True) + glob.glob(os.path.join(HERE, "site", "layouts", "**", "*.*"), recursive=True)
        for path in sources:  # CAT-36g: no internal link to an alias
            with open(path, encoding="utf-8") as f:
                body = f.read()
            if path.startswith(CONTENT):
                body = body.split("\n---\n", 1)[1]
            for old in moved:
                self.assertNotRegex(body, rf"blog/{old}/", os.path.relpath(path, HERE))

    def test_generator_mentions_linked(self):  # CAT-11h
        names = [f[:-5] for f in os.listdir(os.path.join(HERE, "..", "generators"))]
        content = os.path.join(HERE, "site", "content")
        for section in ("guides", "recipes", "blog"):
            for f in os.listdir(os.path.join(content, section)):
                with open(os.path.join(content, section, f), encoding="utf-8") as fh:
                    body = fh.read().split("---", 2)[2]
                for name in names:
                    mentioned = re.search(rf"(?<![\w/-])`?{re.escape(name)}`? generators?\b", body, re.IGNORECASE)
                    if mentioned:
                        self.assertTrue(f"](/generators/{name}/" in body, f"{section}/{f}: {name} generator not linked")

    def test_indexnow_key(self):  # CAT-11i
        with open(os.path.join(self.out, "9402a7122cd662ad840c013f9c6f7906.txt"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "9402a7122cd662ad840c013f9c6f7906")

    def test_share_links(self):  # CAT-36c, CAT-36d
        post = self.page("blog", "kapitan-generators-as-supply-chain-artifacts")
        url = "https://kadet-hub.org/blog/kapitan-generators-as-supply-chain-artifacts/"
        title = "Kapitan generators as supply-chain artifacts"
        description = _unescape(re.search(r'<meta name="description" content="([^"]+)">', post)[1])
        q = urllib.parse.quote_plus  # Go's url.QueryEscape, behind Hugo's urlquery
        prefill = f'---\ntitle: "{title}"\npublished: false\ncanonical_url: {url}\n---\n\n{description}\n\nRead the full post: {url}\n'
        links = re.findall(r'<a class="icon-button" href="([^"]+)" target="_blank" rel="nofollow noopener noreferrer" aria-label="([^"]+)">', post)
        self.assertEqual([(_unescape(h), label) for h, label in links], [
            (f"https://www.linkedin.com/sharing/share-offsite/?url={q(url)}", "Share on LinkedIn"),
            (f"https://bsky.app/intent/compose?text={q(title + ' ' + url)}", "Share on Bluesky"),
            (f"https://x.com/intent/tweet?text={q(title)}&url={q(url)}", "Share on X"),
            (f"https://news.ycombinator.com/submitlink?u={q(url)}&t={q(title)}", "Share on Hacker News"),
            (f"https://www.reddit.com/submit?url={q(url)}&title={q(title)}", "Share on Reddit"),
            (f"https://dev.to/new?prefill={q(prefill)}", "Cross-post to dev.to"),
        ])
        self.assertIn(f'<div class="share" data-title="{title}" data-url="{url}">', post)
        self.assertRegex(post, r'<button type="button" class="share-native icon-button" aria-label="[^"]+" hidden>')
        form = re.search(r'<form class="share-mastodon" hidden>.*?</form>', post, re.DOTALL)[0]
        self.assertIn('<label for="mastodon-server">', form)
        pattern = _unescape(re.search(r'<input id="mastodon-server" name="server" [^>]*pattern="([^"]+)"', form)[1])
        for host, ok in [("mastodon.social", True), (" hachyderm.io ", True), ("https://mastodon.social", False),
                         ("mastodon.social/share", False), ("@me@mastodon.social", False), ("localhost", False)]:
            self.assertEqual(bool(re.fullmatch(pattern, host)), ok, host)
        with open(os.path.join(self.out, "site.js"), encoding="utf-8") as f:
            script = f.read()
        self.assertIn("navigator.share", script)
        self.assertIn('localStorage.setItem("mastodon"', script)
        self.assertIn("/share?text=${encodeURIComponent(", script)
        self.assertIn("under the key <code>mastodon</code>", self.page("privacy"))  # LEG-1
        for page in (self.page(), self.page("blog"), self.page("guides", "writing-a-kapitan-generator"),
                     self.page("recipes", "kafka"), self.page("generators", "demo")):
            self.assertNotIn('class="share"', page)
            self.assertNotIn("share-offsite", page)

    def test_fediverse_verification(self):  # CAT-53
        me = '<link rel="me" href="https://hachyderm.io/@kadethub">'
        creator = '<meta name="fediverse:creator" content="@kadethub@hachyderm.io">'
        heads = {}
        for path in glob.glob(os.path.join(self.out, "**", "*.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                head = f.read().split("</head>")[0]
            if 'http-equiv="refresh"' not in head:  # a Hugo alias page is a redirect (CAT-36f)
                heads[os.path.relpath(path, self.out)] = head
        self.assertGreater(len(heads), 20)
        for path, head in heads.items():
            self.assertIn(me, head, path)
        self.assertIn(creator, heads[os.path.join("blog", "kapitan-generators-as-supply-chain-artifacts", "index.html")])
        for path in ("index.html", os.path.join("generators", "demo", "index.html"), os.path.join("blog", "index.html")):
            self.assertNotIn(creator, heads[path], path)

    def test_how_kadet_hub_works(self):  # CAT-35, CAT-35a, CAT-28, CAT-11b
        html = self.page("guides", "how-kadet-hub-works")
        main = html[html.index("<main"):html.index("</main>")]
        figures = re.findall(r'<figure class="diagram" role="img" aria-labelledby="diagram-([a-z]+)-title" aria-describedby="diagram-\1-desc">'
                             r'<svg\b[^>]*>\s*<title id="diagram-\1-title">[^<]+</title><desc id="diagram-\1-desc">[^<]+</desc>', main)
        self.assertEqual(figures, ["overview", "listing", "release", "consuming", "upstream", "withdraw"])
        for name in figures[1:]:  # every process: its diagram, then its steps
            after = main.split(f'aria-labelledby="diagram-{name}-title"')[1].split("</figure>", 1)[1]
            self.assertTrue(after.lstrip().startswith("<ol>"), name)
        self.assertNotRegex(main, r"<style\b| style=|<\?xml|<!DOCTYPE")
        table = main[main.index("<table>"):main.index("</table>")]
        self.assertIn(">REG-1 to REG-6, REG-8, REG-10</a>", table)
        text = re.sub(r"<[^>]+>", " ", main.replace(table, ""))  # requirement IDs only in the stage table
        self.assertNotRegex(text, r"\b(?:GI|REG|SEC|QA|CMP|PUB|CON|CAT|UPD|INC|DEC)-\d")
        md = self.markdown("guides", "how-kadet-hub-works")
        self.assertTrue(md.startswith("# How kadet-hub works\n\nA [generator](/glossary/#generator) lives in its author's repository."))
        self.assertRegex(md, r"\n## Listing a new generator\n+1\. The author creates a repository from\n")
        for gone in ("{{", "<svg", "<figure", 'name="'):
            self.assertNotIn(gone, md)
        listing = self.page()[self.page().index('<h2 id="listing">'):]
        self.assertIn('<a href="./guides/how-kadet-hub-works/">How kadet-hub works</a>', listing.split("<h3>")[0])

    def test_version_permalinks_and_transparency_log(self):
        html = self.page("generators", "demo")
        for v in ("1.10.0", "1.2.0", "1.0.0"):
            self.assertIn(f'id="v{v}"', html)
            self.assertIn(f'<a class="permalink" href="#v{v}" aria-label="Link to version {v}">#</a>', html)
        self.assertIn('href="https://search.sigstore.dev/?logIndex=3202022821">Rekor entry 3202022821</a>', html)
        self.assertIn('href="https://search.sigstore.dev/?logIndex=17">Rekor entry 17</a>', html)  # yanked keeps its entry
        self.assertNotIn("not-a-number", html)
        newest = code(html[html.index('id="v1.10.0"'):html.index('id="v1.2.0"')])
        self.assertIn("gh attestation verify \\\n  oci://ghcr.io/kadet-hub/demo@sha256:", newest)
        self.assertIn("\n  --owner kadet-hub \\\n  --cert-identity https://", newest)
        for gone in ('id="install"', 'id="verify"', 'id="checks"', 'id="details"'):
            self.assertNotIn(gone, html)  # CAT-19: the newest version is shown once, under Versions
        self.assertEqual(code(html).count("gh attestation verify \\\n  oci://ghcr.io/kadet-hub/demo@sha256:" + "b" * 64), 1)

    def test_one_column_with_table_of_contents(self):
        html = self.page("generators", "demo")
        self.assertNotIn("<aside", html)
        self.assertIn('<nav class="toc rail" aria-labelledby="toc">\n<details open>', html)  # open without JavaScript
        self.assertLess(html.index('class="toc rail"'), html.index('class="main-col stack"'))  # beside the column, not in it
        start = html.index('id="toc"')
        toc = html[start:html.index("</nav>", start)]
        links = ["readme", "versions"]
        self.assertEqual(re.findall(r'href="#([a-z]+)"', toc), links)
        positions = [html.index(f'id="{a}"') for a in links]
        self.assertEqual(positions, sorted(positions))
        old = self.page("generators", "old")  # every version yanked: no readme
        self.assertEqual(re.findall(r'href="#([a-z]+)"', old[old.index('id="toc"'):old.index("</nav>", old.index('id="toc"'))]), ["versions"])

    def card(self, name):
        home = self.page("generators")
        start = home.index(f'data-name="{name}"')
        return home[start:home.index("</li>", start)]

    def test_cards_show_the_same_fields_in_the_same_order(self):  # CAT-22
        for name in ("demo", "plain"):
            card = self.card(name)
            order = ['<svg class="cube', 'class="stretched"', 'class="card-by"', 'class="ver"', 'class="description"', 'class="card-built"',
                     'class="card-foot"', "Published <time", "Scanned 2026-10-10" if name == "demo" else "Not scanned", 'class="fact-link"']
            positions = [card.index(marker) for marker in order]
            self.assertEqual(positions, sorted(positions), name)
            self.assertNotIn("Apache-2.0", card)  # license only on the page
            self.assertEqual(card.count("<a "), 1 + card.count('class="tag"') + card.count('class="fact-link"'))
        self.assertIn('<span class="muted">Built for: not recorded</span>', self.card("plain"))
        self.assertIn('<span class="ver">1.10.0</span>', self.card("demo"))
        # The cube takes the colours of the start page's cargo: teal where the tags name Terraform, indigo otherwise.
        self.assertIn('<svg class="cube h-fam-ind"', self.card("demo"))
        with open(os.path.join(HERE, "site", "layouts", "_partials", "cube.html"), encoding="utf-8") as f:
            self.assertIn('{{ if in . "terraform" }}h-fam-teal{{ else }}h-fam-ind{{ end }}', f.read())

    def test_maintainer_is_text_on_the_card_and_linked_on_the_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = os.path.join(tmp, "site")
            shutil.copytree(os.path.join(HERE, "site"), site)
            os.makedirs(os.path.join(site, "data"))
            shutil.copy(os.path.join(HERE, "..", "policy", "tags.yaml"), os.path.join(site, "data", "tags.yaml"))
            recipe_classes(os.path.join(site, "assets", "classes"))
            with open(os.path.join(site, "data", "catalog.json"), "w", encoding="utf-8") as f:
                json.dump(view(INDEX, OWNER, {"/user/331675722": {"login": "someone"}}.get), f)
            subprocess.run(["hugo", "--quiet", "--source", site, "--destination", os.path.join(tmp, "out")], check=True)
            with open(os.path.join(tmp, "out", "generators", "index.html"), encoding="utf-8") as f:
                home = f.read()
            with open(os.path.join(tmp, "out", "generators", "demo", "index.html"), encoding="utf-8") as f:
                page = f.read()
        self.assertIn('<p class="card-by">by someone</p>', home)  # CAT-22: linked only on the page
        self.assertIn('<dt>Owners</dt><dd><a href="https://github.com/someone">someone</a></dd>', page)

    def test_request_a_feature_goes_to_the_source_repository(self):
        html = self.page("generators", "demo")
        link = re.search(r'<a class="button" href="([^"]+)">Request a feature</a>', html).group(1)
        self.assertTrue(link.startswith("https://github.com/example/demo/issues/new?"))
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(_unescape(link)).query)
        self.assertEqual(query["title"], ["[demo] "])
        self.assertIn("Version: 1.10.0", query["body"][0])
        self.assertIn("Catalog: https://kadet-hub.org/generators/demo/", query["body"][0])
        gitlab = dict(INDEX, generators={"g": {"1.0.0": dict(record("e"), source=dict(record("e")["source"], repo="https://gitlab.com/group/proj.git"))}})
        with tempfile.TemporaryDirectory() as tmp, open(os.path.join(build(gitlab, tmp), "generators", "g", "index.html"), encoding="utf-8") as f:
            page = f.read()
        link = re.search(r'<a class="button" href="([^"]+)">Request a feature</a>', page).group(1)
        self.assertTrue(link.startswith("https://gitlab.com/group/proj/-/issues/new?"))
        self.assertIn("issue[title]", urllib.parse.unquote(_unescape(link)))
        own = dict(INDEX, generators={"g": {"1.0.0": dict(record("e"), source=dict(record("e")["source"], repo=f"https://github.com/{OWNER}/generators.git"))}})
        with tempfile.TemporaryDirectory() as tmp, open(os.path.join(build(own, tmp), "generators", "g", "index.html"), encoding="utf-8") as f:
            page = f.read()
        link = re.search(r'<a class="button" href="([^"]+)">Request a feature</a>', page).group(1)
        query = urllib.parse.parse_qs(urllib.parse.urlsplit(_unescape(link)).query)
        self.assertTrue(link.startswith(f"https://github.com/{OWNER}/generators/issues/new?"))
        self.assertEqual((query["template"], query["generator"], query["version"]), (["feature-request.yml"], ["g"], ["1.0.0"]))

    def test_sort_keys(self):  # CAT-10
        home = self.page("generators")
        self.assertIn('<select id="sort">', home)
        self.assertIn('data-name="demo" data-published="2026-10-09T05:34:57Z" data-popularity="40"', home)
        self.assertIn('<option value="popularity">Popularity</option>', home)
        self.assertNotIn('value="stars"', home)

    def test_popularity_score(self):
        from view import pulls, score
        # 10·log2(1+3) + 4·log2(1+0) + 2·log2(1+1200) = 20 + 0 + 20.46
        self.assertEqual(score(3, 0, 1, 1200), 40)
        self.assertEqual(score(0, 0, 6, 229), 16)
        self.assertEqual(score(10, 0, 1, 5), 40)
        self.assertEqual(score(0, 12, 6, 0), 6)  # 12 stars shared by 6 generators count as 2
        with tempfile.TemporaryDirectory() as tmp:
            page = os.path.join(tmp, "p.html")
            for text, expected in (("Total downloads 229", 229), ("Total downloads</span> <h3>1.2k</h3>", 1200),
                                   ("Total downloads 3,456", 3456), ("Total downloads 2M", 2000000), ("no count", None)):
                with open(page, "w", encoding="utf-8") as f:
                    f.write(text)
                self.assertEqual(pulls(page), expected, text)
            self.assertIsNone(pulls(os.path.join(tmp, "missing.html")))

    def test_previous_build_supplies_the_readme_of_an_unchanged_digest(self):
        from view import load_previous
        with tempfile.TemporaryDirectory() as tmp:
            prev = os.path.join(tmp, "catalog.json")
            digest = INDEX["generators"]["demo"]["1.10.0"]["digest"]
            with open(prev, "w", encoding="utf-8") as f:
                json.dump({"generators": [{"name": "demo", "latest": {"digest": digest}, "readme": "# Kept", "changelog": {"1.10.0": "- kept", "1.2.0": 1},
                                           "sources": {"gateway.networking.k8s.io": "Gateway API", "x.io": 1}},
                                          {"name": "big", "latest": {"digest": "sha256:x"}, "readme": "x" * (README_MAX + 1)}]}, f)
            previous = load_previous(prev)
        self.assertEqual(previous, {("demo", digest): {"readme": "# Kept", "changelog": {"1.10.0": "- kept"},
                                                       "sources": {"gateway.networking.k8s.io": "Gateway API", "x.io": None}}})  # oversized README dropped
        result = view(INDEX, OWNER, lambda _: None, previous=previous)
        g = result["generators"][0]
        self.assertEqual((g["readme"], g["changelog"]), ("# Kept", {"1.10.0": "- kept"}))  # CAT-36b
        self.assertEqual(result["software"], {"gateway.networking.k8s.io": "Gateway API"})  # CAT-29c
        moved = {"generators": dict(INDEX["generators"], demo=dict(INDEX["generators"]["demo"], **{"1.11.0": record("f")}))}
        self.assertIsNone(view(moved, OWNER, lambda _: None, previous=previous)["generators"][0]["readme"])  # new digest
        with open(os.path.join(self.out, "catalog.json"), encoding="utf-8") as f:
            self.assertIn("demo", [g["name"] for g in json.load(f)["generators"]])  # published for the next build

    def test_popularity_page_and_links(self):
        page = self.page("popularity")
        self.assertIn("score = round( 10 · log2(1 + 👍)", page)
        self.assertIn('<tr id="demo"><th scope="row"><a href="../generators/demo/">demo</a></th><td>3</td><td>0 ÷ 1</td><td>1200</td><td>40</td></tr>', page)
        self.assertIn("<td>not read</td>", page)  # old: no package page
        self.assertIn('<a class="fact-link" href="../popularity/#demo">Popularity 40</a>', self.card("demo"))
        self.assertIn("· 1200 pulls</dd>", self.page("generators", "demo"))

    def test_badge(self):  # CAT-32, CAT-32a
        for name, message, color in (("demo", "1.10.0", "blue"), ("old", "not listed", "lightgrey")):
            with open(os.path.join(self.out, "generators", name, "badge.json"), encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"schemaVersion": 1, "label": "kadet-hub", "message": message, "color": color})
        self.assertFalse(os.path.exists(os.path.join(self.out, "guides", "writing-a-kapitan-generator", "badge.json")))
        html = self.page("generators", "demo")
        section = html[html.index('<details class="badge-snippet">'):html.index("</details>", html.index('<details class="badge-snippet">'))]
        # CAT-32a: below the page's actions in the head band, not a section or the rail
        self.assertRegex(html, r'Report a problem</a></p>\s*<details class="badge-snippet">')
        self.assertLess(html.index('<details class="badge-snippet">'), html.index("</header>", html.index('<header class="page-head">')))
        snippet = code(re.search(r'<pre id="badge-markdown"><code>(.*?)</code></pre>', section, re.DOTALL).group(1))
        self.assertEqual(snippet, "[![kadet-hub](https://img.shields.io/endpoint?url=https://kadet-hub.org/generators/demo/badge.json)]"
                               "(https://kadet-hub.org/generators/demo/)")
        self.assertIn('data-copy="badge-markdown"', section)
        self.assertNotIn("badge-snippet", self.page("generators", "old"))  # no listed version, no snippet
        for page in (html, self.page("generators", "old")):
            self.assertNotRegex(page, r"<img\b[^>]*shields")
            csp = re.search(r'Content-Security-Policy" content="([^"]*)"', page).group(1)
            self.assertEqual(csp, "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' https://stats.kadet-hub.org; "
                                  "connect-src 'self' https://stats.kadet-hub.org; base-uri 'none'; form-action 'self'")  # CAT-3a, CAT-60a, CAT-67g
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            self.assertNotIn("badge.json", f.read())

    def test_wanted_page(self):  # CAT-31, CAT-3
        page = self.page("wanted")
        items = re.findall(rf'<li><a href="https://github.com/{OWNER}/registry/issues/(\d+)">([^<]*)</a>', page)
        self.assertEqual(items, [("9", "loki"), ("4", "keycloak"), ("7", "&lt;script&gt;alert(5)&lt;/script&gt;[31m cert-manager")])
        self.assertIn('👍 5 · last activity <time datetime="2026-10-06T10:00:00Z">2026-10-06</time> · opened '
                      '<time datetime="2026-10-05T09:00:00Z">2026-10-05</time>', page)
        for gone in ("body text", "not a number", "<script>alert(5)", "\u202e", "\x1b"):
            self.assertNotIn(gone, page)
        # CAT-41: the recipe requests of kadet-hub/recipes in their own section, after the generators.
        self.assertLess(page.index('<h2 id="registry">Generators</h2>'), page.index('<h2 id="recipes">Recipes</h2>'))
        recipes = re.findall(rf'<li><a href="https://github.com/{OWNER}/recipes/issues/(\d+)">([^<]*)</a>', page)
        self.assertEqual(recipes, [("5", "Paperless-ngx"), ("3", "Immich &lt;b&gt;x&lt;/b&gt;")])
        self.assertLess(page.index('<h2 id="recipes">'), page.index(f"{OWNER}/recipes/issues/5"))
        self.assertRegex(page, rf'<a href="https://github.com/{OWNER}/recipes/issues/new\?template=recipe-request.yml"[^>]*>recipe request form</a>')
        # CAT-67: the request form and this page follow the start page's tiles, as links.
        self.assertRegex(self.page(), r'(?s)<ul class="dests">.*</ul>\n<p class="more">Nothing fits\? <a href="https://github.com/kadet-hub/registry/issues/new\?'
                                      r'template=generator-request.yml">Request a generator</a> or look at the <a href="\./wanted/">wanted generators</a>\.')

    def test_wanted_page_without_requests(self):  # CAT-31
        texts = []
        for wanted, wanted_recipes in (([], []), (None, None), ([], None)):
            with tempfile.TemporaryDirectory() as tmp:
                paths = []
                for name, data in (("wanted.json", wanted), ("wanted-recipes.json", wanted_recipes)):
                    paths.append(None if data is None else os.path.join(tmp, name))
                    if data is not None:
                        with open(paths[-1], "w", encoding="utf-8") as f:
                            json.dump(data, f)
                with open(os.path.join(build(INDEX, tmp, wanted=paths[0], wanted_recipes=paths[1]), "wanted", "index.html"), encoding="utf-8") as f:
                    texts.append(f.read())
        empty, unread, mixed = texts
        self.assertIn("No generator request is open.", empty)
        self.assertIn(f'href="https://github.com/{OWNER}/registry/issues/new?template=generator-request.yml"', empty)
        self.assertIn("No recipe request is open.", empty)  # CAT-41
        self.assertIn(f'href="https://github.com/{OWNER}/recipes/issues/new?template=recipe-request.yml">Request a recipe</a>', empty)
        self.assertIn("The open generator requests could not be read when this page was built.", unread)
        self.assertIn("The open recipe requests could not be read when this page was built.", unread)
        self.assertIn(f'href="https://github.com/{OWNER}/recipes/issues?q=is%3Aissue+is%3Aopen+label%3Arecipe-request"', unread)
        self.assertIn("No generator request is open.", mixed)  # one list unread leaves the other
        self.assertIn("The open recipe requests could not be read", mixed)
        for page in texts:
            self.assertNotIn("<ol", page)

    def rows(self, page, section):
        """The rows of the tables in a section of a page, each as its cell texts."""
        part = page.split(f'<h2 id="{section}">')[1].split("<h2")[0]
        return [re.findall(r"<t[hd][^>]*>(?:<a [^>]*>)?([^<]*)", row) for row in re.findall(r"<tr>(.*?)</tr>", part)]

    def test_stats_page(self):  # CAT-33, CAT-3, CAT-25
        page = self.page("stats")
        self.assertRegex(page, r'<p>Built <time datetime="\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ">\d{4}-\d\d-\d\d \d\d:\d\d UTC</time> '
                               r"from index serial 7, the generators' package pages on GitHub and the gate's comments")
        self.assertEqual(self.rows(page, "pulls"), [["Generator", "Pulls"], ["demo", "1200"], ["old", "not read"], ["plain", "not read"],
                                                    ["All generators", "1200"]])
        self.assertIn('<a href="../generators/old/">old</a>', page)
        self.assertEqual(self.rows(page, "versions"), [["Month", "Versions published", "Of these yanked"], ["2026-10", "4", "2"], ["2026-09", "1", "0"]])
        self.assertEqual(self.rows(page, "gate"), [
            ["Entry pull requests", "With a gate result", "Rejected at least once"],
            ["New entries", "1", "1"], ["Updates", "2", "1"], ["Other, such as removals", "1", "1"], ["All", "4", "3"],
            ["Requirement", "Rejected pull requests"],
            ["REG-1", "2"], ["CMP-5", "1"], ["QA-6", "1"], ["QA-10", "1"], ["REG-9", "1"], ["SEC-3", "1"], ["No requirement ID in the report", "1"]])
        with open(os.path.join(self.out, "catalog.json"), encoding="utf-8") as f:
            published = f.read()
        for gone in ("alert(6)", "XSS-1", "SEC-9", "GI-2", "QA-11", "guarddog", "mallory", "looks good"):  # CAT-3: IDs and counts only
            self.assertNotIn(gone, page)
            self.assertNotIn(gone, published)
        self.assertNotIn("goatcounter.com/api", page)
        self.assertIn('<a href="./stats/">Statistics</a>', self.page())

    def test_stats_page_without_data(self):  # CAT-33
        texts = []
        for gate in (None, [], [GATE[5]]):
            with tempfile.TemporaryDirectory() as tmp:
                path = None
                if gate is not None:
                    path = os.path.join(tmp, "gate.json")
                    with open(path, "w", encoding="utf-8") as f:
                        json.dump(gate, f)
                with open(os.path.join(build({"serial": 1, "generators": {}}, tmp, gate=path), "stats", "index.html"), encoding="utf-8") as f:
                    texts.append(f.read())
        unread, empty, passed = texts
        self.assertIn("The gate results could not be read when this page was built.", unread)
        self.assertIn("No entry pull request has a gate result yet.", empty)
        self.assertIn("The gate rejected no entry pull request.", passed)
        self.assertIn("<tr><th scope=\"row\">All</th><td>1</td><td>0</td></tr>", passed)
        for page in texts:
            self.assertIn("No generator is published yet.", page)
            self.assertIn("No version is published yet.", page)
            self.assertNotIn("<th scope=\"col\">Requirement</th>", page)

    def test_thumbs_up_from_discussions(self):
        self.assertIn(f'<a href="https://github.com/{OWNER}/registry/discussions/5">👍 3</a> on GitHub Discussions', self.page("generators", "demo"))
        self.assertNotIn("evil.example", self.page("generators", "old"))  # CAT-20: only this registry's discussions
        self.assertNotIn("Thumbs up</dt>", self.page("generators", "old"))

    def test_seo(self):
        result = subprocess.run([sys.executable, "-I", SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout), (0, ""))  # CAT-11d: every page
        self.assertIn('<link rel="canonical" href="https://kadet-hub.org/">', self.page())
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', self.page("generators", "demo"), re.DOTALL).group(1)
        self.assertNotIn("<", ld)
        self.assertEqual(json.loads(ld)["description"], "<script>alert(1)</script>")

    def test_generator_titles_name_the_output(self):  # CAT-11: the output its tags vouch for, shortened to stay within 65
        long = "long-" + "n" * 34  # the 39 characters REG-2 allows
        tags = {"cloudnative-pg": ("kubernetes", "operators"), "opentelemetry-operator": ("kubernetes",), long: ("kubernetes",),
                "terraform-aws": ("terraform",), "ab": (), "kind": ("kubernetes", "clusters"), "kubernetes": ("kubernetes",),
                "eks": ("kubernetes", "terraform"), "kubernetes-tf": ("kubernetes", "terraform")}
        with tempfile.TemporaryDirectory() as tmp:
            # 1.7.0: the test recipes link kubernetes/#v1.7.0 (CAT-11q)
            out = build({"serial": 1, "generators": {n: {"1.7.0": record("a", tags=t)} for n, t in tags.items()}}, tmp)
            result = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
            found = {}
            for name in tags:
                with open(os.path.join(out, "generators", name, "index.html"), encoding="utf-8") as f:
                    found[name] = _unescape(re.search(r"<title>([^<]*)</title>", f.read()).group(1))
        self.assertEqual((result.returncode, result.stdout), (0, ""))  # CAT-11d
        self.assertEqual(found, {"cloudnative-pg": "cloudnative-pg Kubernetes manifests from a Kapitan generator",
                                 "opentelemetry-operator": "opentelemetry-operator Kubernetes manifests from Kapitan",
                                 long: f"{long} · Kapitan generator",
                                 "terraform-aws": "terraform-aws Terraform JSON from a Kapitan generator",
                                 "ab": "ab · Kapitan generator · kadet-hub",
                                 "kind": "kind cluster config from a Kapitan generator",  # a cluster, not workloads
                                 "kubernetes": "kubernetes manifests from a Kapitan generator",  # not "kubernetes Kubernetes"
                                 "eks": "eks Kubernetes manifests and Terraform JSON from Kapitan",  # both outputs, not the first
                                 "kubernetes-tf": "kubernetes-tf manifests and Terraform JSON from Kapitan"})

    def test_generator_descriptions_padded_and_cut(self):  # CAT-11: any description the manifest schema allows, 1 to 300 characters
        descriptions = {"one": "x", "short": "Renders a ConfigMap for an app with its labels and one key per value of the inventory, in one file.",
                        "long": " ".join(["Renders"] * 37)}
        with tempfile.TemporaryDirectory() as tmp:
            out = build({"serial": 1, "generators": {n: {"1.0.0": record(d, description=t)} for (n, t), d in zip(descriptions.items(), "abc")}}, tmp)
            found = {n: _unescape(re.search(r'<meta name="description" content="([^"]*)"', read(out, "generators", n, "index.html")).group(1))
                     for n in descriptions}
        self.assertEqual({n: 110 <= len(d) <= 160 for n, d in found.items()}, dict.fromkeys(descriptions, True), found)
        self.assertEqual(found["one"], "x A Kapitan generator on kadet-hub, gate-checked and attested. Each listed version comes with its inventory "
                                       "entry and the command that verifies it.")

    def test_seo_check_finds_violations(self):
        with tempfile.TemporaryDirectory() as tmp:
            arts = os.path.join(tmp, "artifacts")
            os.mkdir(arts)
            artifact(os.path.join(arts, "demo.tar"), {"README.md": "# Demo\n\n### Skips a level\n"})
            out = build({"serial": 1, "generators": {"demo": {"1.0.0": record("a")}}}, tmp, arts)
            path = os.path.join(out, "privacy", "index.html")
            with open(path, encoding="utf-8") as f:
                html = f.read()
            with open(path, "w", encoding="utf-8") as f:
                f.write(html.replace("</main>", '<h1>Again</h1><h4>Deep</h4><img src="x.png" alt=""><a href="../?tags=helm">helm</a>'
                                        '<h2>Cards</h2><ul class="cards"><li><h3>name</h3></li></ul></main>'))
            os.makedirs(os.path.join(out, "generators", "renamed"))  # a Hugo alias page is not checked
            with open(os.path.join(out, "generators", "renamed", "index.html"), "w", encoding="utf-8") as f:
                f.write('<!DOCTYPE html><html><head><title>https://kadet-hub.org/generators/demo/</title>'
                        '<meta http-equiv="refresh" content="0; url=https://kadet-hub.org/generators/demo/"></head></html>')
            result = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.splitlines(), [
            "CAT-11: privacy/index.html: 2 h1, not one",
            "CAT-8a: privacy/index.html: internal link with ?tags=: ../?tags=helm",
            "CAT-11b: privacy/index.html: h4 follows h1",  # the README's skip is clamped (CAT-11e)
            "CAT-11c: privacy/index.html: img x.png has no alt text",
            "CAT-11s: privacy/index.html: img x.png has no width and height",
            "CAT-11b: privacy/index.html: h3 inside a card list",
            "CAT-11q: privacy/index.html: link to x.png: no such page or file",
        ])

    def test_seo_rules_find_violations(self):  # CAT-11d: CAT-11, CAT-11p, CAT-11q to CAT-11w, CAT-11y, CAT-11z and CAT-67k with seo_rules.json
        with open(seo_check.RULES, encoding="utf-8") as f:
            rules = json.load(f)
        self.assertEqual(seo_check.check(self.out, rules, fixture=True), [])
        strict = seo_check.check(self.out, rules)  # without --fixture the fixture index's missing generator pages count
        self.assertIn("CAT-11q: guides/talos-machine-config/index.html: link to ../../generators/talos/: no such page or file", strict)
        self.assertEqual({line.split(":")[0] for line in strict}, {"CAT-11q"})
        rules["queries"] = {"guides/same-app/index.html": "kustomize json patch add to array",
                            "guides/talos-machine-config/index.html": "talos machine config"}
        with tempfile.TemporaryDirectory() as tmp:
            out = shutil.copytree(self.out, os.path.join(tmp, "out"))
            def change(path, old, new):
                with open(os.path.join(out, path), encoding="utf-8") as f:
                    html = f.read()
                self.assertIn(old, html, path)
                with open(os.path.join(out, path), "w", encoding="utf-8") as f:
                    f.write(html.replace(old, new, 1))
            with open(os.path.join(out, "big.js"), "w", encoding="utf-8") as f:
                f.write("//" + "x" * 20000)
            noise = "".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(800))  # gzip leaves about half of it
            with open(os.path.join(out, "extra.css"), "w", encoding="utf-8") as f:  # with style.css above both CSS budgets (CAT-11u)
                f.write('@font-face { font-family: X; src: url("https://fonts.example.org/x.woff2"); }' + f" .x {{ --x: {noise}; }}")
            with open(os.path.join(out, "style.css"), "a", encoding="utf-8") as f:
                f.write("/* a note */\n")
            css = os.path.getsize(os.path.join(out, "style.css")) + os.path.getsize(os.path.join(out, "extra.css"))
            js = sum(os.path.getsize(os.path.join(out, name)) for name in ("theme.js", "site.js", "count.js", "big.js"))
            with open(os.path.join(out, "extra.css"), "rb") as f:
                packed = len(gzip.compress(f.read(), 9))
            short = "How kadet-hub.org handles personal data: no cookies, nothing from other origins."
            change("privacy/index.html", '<html lang="en">', "<html>")
            change("privacy/index.html", '<meta name="viewport" content="width=device-width, initial-scale=1">', "")
            change("privacy/index.html", "script-src 'self';", "script-src 'self' https://cdn.example.org;")
            change("privacy/index.html", "</head>", '<script src="https://cdn.example.org/x.js"></script><script src="../big.js"></script>'
                                                    '<link rel="stylesheet" href="https://styles.example.org/x.css"><link rel="stylesheet" href="../extra.css"></head>')
            change("privacy/index.html", "</main>", '<img src="../favicon.svg" alt="logo"><a href="../glossary/#no-such-term">term</a>'
                                                    '<a href="../nowhere/">gone</a><a href="../blog/bitnami/">moved</a>'
                                                    '<a href="http://kadet-hub.org/imprint/">imprint</a><a href="https://www.kadet-hub.org/">home</a>'
                                                    '<script type="application/ld+json">{"@type":"ItemList","itemListElement":'
                                                    '[{"@type":"ListItem","position":1,"url":"https://kadet-hub.org/generators/demo/"}]}</script></main>')
            change("privacy/index.html", '<meta name="description" content="How kadet-hub.org handles personal data. The site sets no cookies and loads nothing '
                                         'from other origins; GitHub Pages hosts it.">', f'<meta name="description" content="{short}">')
            change("generators/index.html", '"position":2,"url":"https://kadet-hub.org/generators/plain/"', '"position":2,"url":"https://kadet-hub.org/generators/demo/"')
            change("guides/same-app/index.html", '<a href="../../guides/helm-vs-terraform/">', '<a href="../../guides/">')
            change("quickstart/index.html", '"@type":"TechArticle"', '"@type":"Article"')
            change("guides/cert-manager-helm-chart-patches/index.html", '<div class="highlight"><pre', '<h2 id="early">Early</h2><div class="highlight"><pre')
            change("guides/same-app/index.html", '"@type":"TechArticle"', '"@type":"Article"')
            change("blog/kapitan-generators-as-supply-chain-artifacts/index.html", '<script type="application/ld+json">{', '<script type="application/ld+json">{{')
            change("index.html", '<a href="./guides/verify-oci/">', '<a href="./guides/">')
            change("wanted/index.html", "</head>", '<meta name="robots" content="noindex"></head>')
            change("stats/index.html", '<link rel="canonical" href="https://kadet-hub.org/stats/">', '<link rel="canonical" href="https://kadet-hub.org/stats/?from=x">')
            os.makedirs(os.path.join(out, "Not_A_Slug"))
            with open(os.path.join(out, "imprint", "index.html"), encoding="utf-8") as f:
                imprint = f.read()
            with open(os.path.join(out, "Not_A_Slug", "index.html"), "w", encoding="utf-8") as f:
                f.write(imprint.replace("https://kadet-hub.org/imprint/", "https://kadet-hub.org/Not_A_Slug/"))
            change("sitemap.xml", "</urlset>", "<url><loc>https://kadet-hub.org/Not_A_Slug/</loc></url><url><loc>https://kadet-hub.org/missing/</loc></url></urlset>")
            with open(os.path.join(out, "robots.txt"), "a", encoding="utf-8") as f:
                f.write("\nDisallow: /playground/\n")
            found = seo_check.check(out, rules, fixture=True)
        self.assertEqual(found, [
            "CAT-11z: style.css: has a comment",
            ("CAT-11t: blog/kapitan-generators-as-supply-chain-artifacts/index.html: JSON-LD does not parse: "
             "Expecting property name enclosed in double quotes: line 1 column 2 (char 1)"),
            "CAT-11t: blog/kapitan-generators-as-supply-chain-artifacts/index.html: no BlogPosting JSON-LD",
            "CAT-11y: generators/index.html: ItemList JSON-LD does not list the 2 generator cards in their order (2 entries)",
            "CAT-11p: guides/cert-manager-helm-chart-patches/index.html: no code block starting with 'resources:' before the first h2",
            "CAT-11t: guides/same-app/index.html: no TechArticle JSON-LD",
            ("CAT-11v: guides/same-app/index.html: neither the title, the h1 nor the first paragraph after it has every word of "
             "'kustomize json patch add to array'"),
            f"CAT-11: privacy/index.html: meta description has {len(short)} characters, not 110 to 160: {short}",
            "CAT-11s: privacy/index.html: img ../favicon.svg has no width and height",
            "CAT-11s: privacy/index.html: html has no lang",
            "CAT-11s: privacy/index.html: no viewport meta with width=device-width",
            "CAT-11q: privacy/index.html: link to ../glossary/#no-such-term: no id no-such-term on glossary/index.html",
            "CAT-11q: privacy/index.html: link to ../nowhere/: no such page or file",
            "CAT-11q: privacy/index.html: link to the redirect page ../blog/bitnami/",
            "CAT-11q: privacy/index.html: link to http://kadet-hub.org/imprint/ goes through a redirect to https://kadet-hub.org",
            "CAT-11q: privacy/index.html: link to https://www.kadet-hub.org/ goes through a redirect to https://kadet-hub.org",
            "CAT-11y: privacy/index.html: ItemList JSON-LD does not list the 0 generator cards in their order (1 entries)",
            "CAT-11u: privacy/index.html: CSP script-src is 'self' https://cdn.example.org, not within 'self'",
            "CAT-11u: privacy/index.html: style from https://styles.example.org",
            f"CAT-11u: extra.css: {packed} bytes with gzip, more than the budget of 14000",
            "CAT-11u: privacy/index.html: font from https://fonts.example.org in extra.css",
            "CAT-11u: privacy/index.html: script from https://cdn.example.org",
            f"CAT-11u: privacy/index.html: loads {css} bytes of css, more than the budget of 100000",
            f"CAT-11u: privacy/index.html: loads {js} bytes of js, more than the budget of 46000",
            "CAT-11t: quickstart/index.html: no TechArticle JSON-LD",
            "CAT-11w: guides/helm-vs-terraform/index.html: linked from 1 other page, not two",
            "CAT-11w: guides/verify-oci/index.html: linked from 1 other page, not two",  # the home page's link is gone (CAT-67k)
            "CAT-67k: index.html: Selected guides does not link guides/verify-oci/",
            "CAT-11r: Not_A_Slug/index.html: path segment Not_A_Slug is not a slug",
            "CAT-11r: Not_A_Slug/index.html: no other page links it",
            "CAT-11r: sitemap.xml: https://kadet-hub.org/missing/ is no page of the build",
            "CAT-11r: stats/index.html: canonical URL https://kadet-hub.org/stats/?from=x is not its sitemap URL https://kadet-hub.org/stats/",
            "CAT-11r: wanted/index.html: in sitemap.xml but noindex",
            "CAT-11r: robots.txt: Disallow: /playground/",
        ])

    def test_generator_page_links_its_guides(self):  # CAT-80
        self.assertNotIn('id="guides"', self.page("generators", "demo"))
        index = {"serial": 1, "generators": {"talos": {"1.0.0": record("a")}, "cloudnative-pg": {"1.0.0": record("b")}}}
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp)
            talos, cnpg = (read(out, "generators", name, "index.html") for name in ("talos", "cloudnative-pg"))
        self.assertIn('<section class="guides" aria-labelledby="guides">\n<h2 id="guides">Guides</h2>\n<ul><li><a href="../../guides/talos-machine-config/">'
                      "Talos machine config for Kubernetes from a Kapitan inventory</a></li></ul>\n</section>", talos)
        self.assertIn('<li><a href="../../guides/kustomize-json-patch-helm-chart/#cloudnative-pg-topology-spread-constraints">'
                      "CloudNativePG cluster chart: topologySpreadConstraints</a></li>", cnpg)
        self.assertRegex(talos, r'<li><a href="#guides">Guides</a></li>\s*<li><a href="#versions">Versions</a>')  # CAT-19
        with tempfile.TemporaryDirectory() as tmp:  # an anchor without its heading fails the build
            site = shutil.copytree(os.path.join(HERE, "site"), os.path.join(tmp, "site"))
            guide = os.path.join(site, "content", "guides", "talos-machine-config.md")
            with open(guide, encoding="utf-8") as f:
                text = f.read()
            with open(guide, "w", encoding="utf-8") as f:
                f.write(text.replace("generator_links: [talos]\n", "generator_links: [talos#no-such-heading]\n", 1))
            os.makedirs(os.path.join(site, "data"))
            shutil.copy(os.path.join(HERE, "..", "policy", "tags.yaml"), os.path.join(site, "data", "tags.yaml"))
            recipe_classes(os.path.join(site, "assets", "classes"))
            with open(os.path.join(site, "data", "catalog.json"), "w", encoding="utf-8") as f:
                json.dump(view(index, OWNER, lambda _: None), f)
            built = subprocess.run(["hugo", "--logLevel", "error", "--source", site, "--destination", os.path.join(tmp, "out")],
                                   capture_output=True, text=True, check=False)
        self.assertNotEqual(built.returncode, 0)
        self.assertIn("CAT-80: guides/talos-machine-config.md: generator_links names #no-such-heading, which no heading has", built.stderr)

    def test_about_page(self):  # CAT-81
        about = self.page("about")
        self.assertIn("<h1>How the kadet-hub guides are tested</h1>", about)
        main = about[about.index("<main"):about.index("</main>")]
        for repo in ("registry", "examples", "recipes"):
            self.assertIn(f'href="https://github.com/{OWNER}/{repo}', main)
        self.assertEqual({u for u in re.findall(r'href="https://github\.com/([^/"]+)', main)}, {OWNER})  # no person's profile
        self.assertIn("written by the kadet-hub maintainers", main)
        for parts in ((), ("generators", "demo"), ("guides", "how-kadet-hub-works")):
            self.assertRegex(re.search(r'<footer class="site">(.*?)</footer>', self.page(*parts), re.DOTALL).group(1), r'<a href="[./]*about/">About</a>')

    def test_home_links_both_guides(self):
        html = self.page()
        for doc in ("consumers.md", "authors.md"):
            self.assertIn(f"https://github.com/{OWNER}/registry/blob/main/docs/{doc}", html)
        self.assertNotIn("No generators listed yet", self.page("generators"))

    def test_home_identity_schema_and_title(self):
        html = self.page()
        title = re.search(r"<title>([^<]*)</title>", html).group(1)
        self.assertTrue(50 <= len(title) <= 60, title)
        self.assertIn("Kubernetes", title)  # CAT-11a: "kapitan" alone is ambiguous in search
        self.assertIn('<h1>Kapitan generators for Kubernetes and Terraform: a signed, <span class="nb">gate-checked</span> Helm alternative</h1>', html)
        self.assertIn("Helm alternative", title)  # CAT-11f
        desc = re.search(r'<meta name="description" content="([^"]*)"', html).group(1)
        self.assertTrue("Helm" in desc and "Kustomize" in desc, desc)
        for slug, start in (("ingress-nginx-to-gateway-api", "ingress-nginx Gateway API migration"), ("generator-helm-or-jinja2", "Kapitan inputs"),
                            ("bitnami-chart-alternatives", "Bitnami alternatives"),
                            ("helm-alternatives-for-kubernetes", "Helm alternatives for Kubernetes"),
                            ("talos-machine-config", "Talos machine config"),
                            ("helm-vs-terraform", "Helm vs Terraform for Kubernetes"),
                            ("argocd-vs-flux", "Argo CD vs Flux"),
                            ("patch-helm-chart", "Patch a Helm chart")):
            self.assertIn(f"<h1>{start}", self.page("guides", slug))
        ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL).group(1))
        types = {node["@type"]: node for node in ld["@graph"]}
        self.assertEqual(types["WebSite"]["url"], "https://kadet-hub.org/")
        self.assertEqual(types["Organization"]["sameAs"], [f"https://github.com/{OWNER}"])
        self.assertEqual(types["WebSite"]["publisher"]["@id"], types["Organization"]["@id"])

    def test_headings_skip_no_level(self):
        for parts in ((), ("generators", "demo"), ("tags", "helm"), ("tags",), ("guides", "writing-a-kapitan-generator"), ("kinds",),
                      ("compatibility",), ("wanted",), ("stats",), ("guides", "how-kadet-hub-works"), ("blog",),
                      ("blog", "kapitan-generators-as-supply-chain-artifacts")):
            levels = [int(h) for h in re.findall(r"<h([1-6])\b", self.page(*parts))]
            self.assertEqual(levels[0], 1, parts)
            for before, after in itertools.pairwise(levels):
                self.assertLessEqual(after, before + 1, parts)
        for parts in (("generators",), ("tags", "helm")):
            cards = self.page(*parts).split('<ul class="cards')[1]
            self.assertIn('<p class="card-name"><a class="stretched"', cards)
            self.assertNotRegex(cards.split("</ul>")[0], r"<h[1-6]\b")  # CAT-11b: card names are no headings
        home = self.page()
        self.assertIn('<summary><h2 id="listing">How a version gets listed</h2></summary>', home)
        for name in ("Generators", "Recipes", "Stacks", "Playground", "Quickstart", "Guides"):  # CAT-11b, CAT-67: tiles, not headings
            self.assertIn(f'<span class="dest-name">{name}', home)

    def test_no_counter_without_a_goatcounter_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["HUGO_PARAMS_GOATCOUNTER"] = ""
            try:
                out = build(INDEX, tmp)
            finally:
                del os.environ["HUGO_PARAMS_GOATCOUNTER"]
            for parts in ((), ("privacy",)):
                with open(os.path.join(out, *parts, "index.html"), encoding="utf-8") as f:
                    html = f.read()
                self.assertNotIn("count.js", html)
                self.assertNotIn("goatcounter.com/count", html)
                self.assertIn("connect-src 'self'; base-uri", html)  # CAT-3a, no counter origin
            self.assertIn("The site runs no analytics or tracking.", html)

    def test_site_counts_on_its_own_instance(self):
        self.assertIn('<script data-goatcounter="https://stats.kadet-hub.org/count" async src="./count.js"></script>', self.page())

    def test_goatcounter_counts_from_the_own_origin(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["HUGO_PARAMS_GOATCOUNTER"] = "https://stats.example.org/"
            try:
                out = build(INDEX, tmp)
            finally:
                del os.environ["HUGO_PARAMS_GOATCOUNTER"]
            with open(os.path.join(out, "index.html"), encoding="utf-8") as f:
                html = f.read()
            self.assertIn('<script data-goatcounter="https://stats.example.org/count" async src="./count.js"></script>', html)
            csp = re.search(r'Content-Security-Policy" content="([^"]*)"', html).group(1)
            self.assertEqual(csp, "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; img-src 'self' https://stats.example.org; "
                                  "connect-src 'self' https://stats.example.org; base-uri 'none'; form-action 'self'")  # CAT-60a, CAT-67g
            self.assertIn("script-src 'self';", csp)
            self.assertIn("img-src 'self' https://stats.example.org;", csp)
            self.assertIn("connect-src 'self' https://stats.example.org;", csp)
            self.assertIn("licenses/goatcounter.txt", html)
            with open(os.path.join(out, "privacy", "index.html"), encoding="utf-8") as f:
                privacy = f.read()
            self.assertIn("https://stats.example.org", privacy)
            self.assertNotIn("runs no analytics", privacy)
        with open(os.path.join(HERE, "site", "static", "count.js"), encoding="utf-8") as f:
            self.assertTrue(f.read().startswith("// GoatCounter: https://www.goatcounter.com\n"))

    def test_readme_headings_skip_no_level(self):  # CAT-11e
        readme = self.readme_html()
        self.assertIn('<h2 id="readme-demo">Demo</h2>', readme)
        self.assertIn('<h3 id="readme-usage">Usage</h3>', readme)
        self.assertIn('<h4 id="readme-skipped-level">Skipped level</h4>', readme)

    def test_generators_without_a_listed_version_have_no_card(self):
        home, tags = self.page("generators"), self.page("tags")  # CAT-26, CAT-26a
        self.assertNotIn('data-name="old"', home)
        self.assertIn('placeholder="Search 2 generators or kinds"', home)
        self.assertIn("Yanked: entry removed", self.page("generators", "old"))  # CAT-5: the page stays
        self.assertIn('id="old"', self.page("popularity"))
        self.assertIn("1 generator tagged helm", tags)

    def test_kind_index(self):  # CAT-29, CAT-29b
        self.assertEqual(os.listdir(os.path.join(self.out, "kinds")), ["index.html"])  # one renderer each: no kind page
        index = self.page("kinds")
        self.assertIn('<h3 id="gateway.networking.k8s.io">gateway.networking.k8s.io', index)
        self.assertLess(index.index('id="core"'), index.index('id="gateway.networking.k8s.io"'))
        self.assertIn('<li><code>ConfigMap</code>: rendered by <a href="../generators/demo/">demo</a>; '
                      'schema shipped by <a href="../generators/plain/">plain</a></li>', index)
        self.assertIn('<li><code>HTTPRoute</code>: rendered by <a href="../generators/demo/">demo</a>; '
                      'schema shipped by <a href="../generators/plain/">plain</a></li>', index)
        self.assertNotIn("Bad Kind", index)
        self.assertNotIn("&lt;b&gt;", index)
        self.assertIn('href="./kinds/"', self.page())  # linked from every page
        with open(os.path.join(self.out, "sitemap.xml"), encoding="utf-8") as f:
            sitemap = f.read()
        self.assertIn("<loc>https://kadet-hub.org/kinds/</loc>", sitemap)
        self.assertNotIn("<loc>https://kadet-hub.org/kinds/core/", sitemap)

    def test_kind_pages_for_kinds_two_generators_render(self):  # CAT-29b, CAT-26, CAT-11
        azure = {"group": "insights.azure.upbound.io", "version": "v1beta1", "kind": "ApplicationInsightsWorkbookTemplate"}
        far = {"group": "a.very.long.group.name.example.com.and.more.example.org", "version": "v1", "kind": "AVeryVeryVeryLongKindNameThatGoesOn"}
        route = {"group": "gateway.networking.k8s.io", "version": "v1", "kind": "HTTPRoute"}
        beta = dict(route, version="v1beta1")
        index = {"serial": 1, "generators": {
            "a": {"1.0.0": dict(record("a", tags=()), kinds=[route, beta, azure, far])},
            "b": {"1.0.0": dict(record("b", tags=()), kinds=[route, azure, far])},
            "c": {"1.0.0": record("c", tags=())},  # no record: ships a schema
            "d": {"1.0.0": dict(record("d", tags=(), yanked="broken"), kinds=[route])},  # CAT-26
            "e": {"1.0.0": dict(record("e", tags=()), kinds=[route]), "1.1.0": dict(record("f", tags=()), kinds=[])}}}
        with tempfile.TemporaryDirectory() as tmp:
            sboms = os.path.join(tmp, "sboms")
            for name, version in (("c", "1.0.0"), ("e", "1.1.0")):  # e has a record, so its SBOM is not read
                sbom(os.path.join(sboms, name, f"{version}.spdx.json"), ["./schemas/gateway.networking.k8s.io/httproute_v1.json"])
            out = build(index, tmp, sboms=sboms)
            result = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
            pages = sorted(os.path.relpath(os.path.join(d, n), out) for d, _, names in os.walk(os.path.join(out, "kinds")) for n in names)
            def read(*parts):
                with open(os.path.join(out, "kinds", *parts, "index.html"), encoding="utf-8") as f:
                    return f.read()
            page, kinds = read("gateway.networking.k8s.io", "httproute"), read()
            titles = [re.search(r"<title>([^<]*)</title>", read(*p)).group(1) for p in
                      (("insights.azure.upbound.io", "applicationinsightsworkbooktemplate"), (far["group"], "averyveryverylongkindnamethatgoeson"))]
            desc = re.search(r'<meta name="description" content="([^"]*)"', read(far["group"], "averyveryverylongkindnamethatgoeson")).group(1)
            with open(os.path.join(out, "sitemap.xml"), encoding="utf-8") as f:
                sitemap = f.read()
            gen_a, gen_c = read("..", "generators", "a"), read("..", "generators", "c")
            for name in ("a", "b"):  # without the generators' links each kind page has one, from /kinds/
                html = re.sub(r'(?s)<section class="kinds".*?</section>', "", read("..", "generators", name))
                with open(os.path.join(out, "generators", name, "index.html"), "w", encoding="utf-8") as f:
                    f.write(html)
            unlinked = [line for line in seo_check.check(out, fixture=True) if line.startswith("CAT-11w")]
        self.assertEqual((result.returncode, result.stdout), (0, ""))  # CAT-11d on every page
        kinds_of_a = [f"{far['group']}/averyveryverylongkindnamethatgoeson/", "gateway.networking.k8s.io/httproute/",
                      "insights.azure.upbound.io/applicationinsightsworkbooktemplate/"]
        self.assertEqual(re.findall(r'<li><a href="../../kinds/([^"]+)"><code>', gen_a), kinds_of_a)  # CAT-82
        self.assertIn('<li><a href="#kinds">Kinds</a></li>', gen_a)
        self.assertNotIn('id="kinds"', gen_c)  # c only ships a schema
        self.assertEqual(unlinked, [f"CAT-11w: kinds/{k}index.html: linked from 1 other page, not two" for k in kinds_of_a])
        self.assertEqual(re.findall(r'"url":"https://kadet-hub.org/generators/([^/]+)/"', page.split('"@type":"ItemList"')[1]), ["a", "b"])  # CAT-11y
        self.assertEqual(pages, [f"kinds/{far['group']}/averyveryverylongkindnamethatgoeson/index.html",
                                 "kinds/gateway.networking.k8s.io/httproute/index.html", "kinds/index.html",
                                 "kinds/insights.azure.upbound.io/applicationinsightsworkbooktemplate/index.html"])
        self.assertIn("<h1>Kapitan generators that render <code>HTTPRoute</code> in gateway.networking.k8s.io</h1>", page)
        self.assertIn("<dd><code>gateway.networking.k8s.io/v1</code>: a, b</dd>", page)
        self.assertIn("<dd><code>gateway.networking.k8s.io/v1beta1</code>: a</dd>", page)
        self.assertIn('<dt>Schema shipped by</dt><dd><a href="../../../generators/c/">c</a></dd>', page)
        self.assertEqual(re.findall(r'data-name="([^"]+)"', page.split('<ul class="cards')[1]), ["a", "b"])
        levels = [int(h) for h in re.findall(r"<h([1-6])\b", page)]
        self.assertEqual((levels[0], max(b - a for a, b in itertools.pairwise(levels))), (1, 1))
        self.assertIn('<li><a href="../kinds/gateway.networking.k8s.io/httproute/"><code>HTTPRoute</code></a>: rendered by '
                      '<a href="../generators/a/">a</a>, <a href="../generators/b/">b</a>; schema shipped by <a href="../generators/c/">c</a></li>', kinds)
        self.assertEqual(titles, ["ApplicationInsightsWorkbookTemplate (insights.azure.upbound.io)",
                                  "AVeryVeryVeryLongKindNameThatGoesOn · kadet-hub"])  # the group goes last
        self.assertTrue(desc.endswith("…") and len(_unescape(desc)) <= 160, desc)
        for url in ("kinds/", "kinds/gateway.networking.k8s.io/httproute/"):
            self.assertIn(f"<loc>https://kadet-hub.org/{url}</loc>", sitemap)

    def test_kinds_without_a_group_split_by_version(self):  # CAT-29, CAT-29b, CAT-29c, CAT-34e
        def gen(d, kinds, *software):
            return {"1.0.0": dict(record(d, tags=()), kinds=[dict(zip(("group", "version", "kind"), k)) for k in kinds],
                                  compatibility=[{"software": s, "version": "1", "source": "tbd"} for s in software])}
        index = {"serial": 1, "generators": {
            "k8s-a": gen("a", [("", "v1", "ConfigMap"), ("apps", "v1", "Deployment"), ("gateway.networking.k8s.io", "v1", "HTTPRoute")],
                         "Kubernetes", "Gateway API"),
            "k8s-b": gen("b", [("", "v1", "ConfigMap")], "Kubernetes"),
            "talos-a": gen("c", [("", "v1alpha1", "ConfigMap"), ("", "v1alpha1", "HostnameConfig"), ("", "v1", "Secret")], "Kubernetes", "Talos"),
            "talos-b": gen("d", [("", "v1alpha1", "ConfigMap")], "Talos"),
            "kyv": gen("e", [("kyverno.io", "v1", "ClusterPolicy")], "Kyverno"),
            "multi": gen("f", [("kyverno.io", "v1", "Policy"), ("cert-manager.io", "v1", "Certificate")], "Kyverno", "cert-manager")}}
        layers = {"k8s-a": {"core": "Kubernetes", "apps": "Kubernetes", "gateway.networking.k8s.io": "Gateway API"}, "k8s-b": {"core": "Kubernetes"},
                  "talos-a": {"core": "Kubernetes", "core/v1alpha1": "Talos"}, "talos-b": {"core/v1alpha1": "Talos"}, "kyv": {"kyverno.io": "Kyverno"},
                  "multi": {"kyverno.io": "Kyverno", "cert-manager.io": "cert-manager"}}
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp, artifacts=sources_layers(tmp, layers))
            result = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
            def read(*parts):
                with open(os.path.join(out, "kinds", *parts, "index.html"), encoding="utf-8") as f:
                    return f.read()
            kinds, core, talos = read(), read("core", "configmap"), read("v1alpha1", "configmap")
            with open(os.path.join(out, "sitemap.xml"), encoding="utf-8") as f:
                sitemap = f.read()
            with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:  # CAT-34e
                command = re.search(r"```sh\ncurl -fsSL https://kadet-hub\.org/catalog\.json \| (jq -r --arg kind .*?)\n```", f.read(), re.DOTALL).group(1)
            lookup = subprocess.run(shlex.split(command) + [os.path.join(out, "catalog.json")], capture_output=True, text=True, check=True)
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertEqual(lookup.stdout, "core k8s-a k8s-b\nv1alpha1 talos-a talos-b\n")
        cards = lambda page: re.findall(r'data-name="([^"]+)"', page.split('<ul class="cards')[1])
        self.assertEqual((cards(core), cards(talos)), (["k8s-a", "k8s-b"], ["talos-a", "talos-b"]))
        self.assertIn("<dd><code>v1</code>: k8s-a, k8s-b</dd>", core)
        self.assertIn("<dd><code>v1alpha1</code>: talos-a, talos-b</dd>", talos)
        self.assertIn("<dt>API group</dt><dd>none: the apiVersion has no group</dd>", talos)
        headings = re.findall(r'<h([23]) id="([^"]+)">(.*?)</h[23]>', kinds)
        self.assertEqual(headings, [
            ("2", "builtin", "Kubernetes built-in APIs"), ("3", "apps", "apps"), ("3", "core", "core (v1)"),
            ("2", "custom", "Custom resources and other APIs"), ("3", "cert-manager.io", "cert-manager.io · cert-manager"),
            ("3", "gateway.networking.k8s.io", "gateway.networking.k8s.io · Gateway API"), ("3", "kyverno.io", "kyverno.io · Kyverno"),
            ("3", "v1alpha1", "v1alpha1 · Talos")])
        for url in ("kinds/core/configmap/", "kinds/v1alpha1/configmap/"):
            self.assertIn(f'href="../{url}"', kinds)
            self.assertIn(f"<loc>https://kadet-hub.org/{url}</loc>", sitemap)

    def test_custom_sections_group_by_domain(self):  # CAT-29d, CAT-29b, CAT-29c
        def gen(d, kinds, *software):
            return {"1.0.0": dict(record(d, tags=()), kinds=[dict(zip(("group", "version", "kind"), k)) for k in kinds],
                                  compatibility=[{"software": s, "version": "1", "source": "tbd"} for s in software])}
        pool = ("pool.kubevirt.io", "v1alpha1", "VirtualMachinePool")
        index = {"serial": 1, "generators": {
            "k8s": gen("a", [("apps", "v1", "Deployment"), ("networking.k8s.io", "v1", "Ingress"), ("autoscaling.k8s.io", "v1", "VerticalPodAutoscaler"),
                             ("gateway.networking.k8s.io", "v1", "HTTPRoute"), ("snapshot.storage.k8s.io", "v1", "VolumeSnapshot")]),
            "kv-a": gen("b", [("kubevirt.io", "v1", "VirtualMachine"), pool, ("cdi.kubevirt.io", "v1beta1", "DataVolume"),
                              ("snapshot.storage.k8s.io", "v1", "VolumeSnapshotClass")], "KubeVirt", "CDI", "Kubernetes CSI external-snapshotter"),
            "kv-b": gen("c", [pool]),
            "iron": gen("d", [("compute.ironcore.dev", "v1alpha1", "Machine"), ("storage.ironcore.dev", "v1alpha1", "Volume")], "IronCore"),
            "cm": gen("e", [("cert-manager.io", "v1", "Certificate")], "cert-manager"),
            "tm": gen("f", [("trust.cert-manager.io", "v1alpha1", "Bundle")], "trust-manager"),
            "multus": gen("g", [("k8s.cni.cncf.io", "v1", "NetworkAttachmentDefinition")], "Multus CNI"),
            "calico": gen("h", [("projectcalico.org", "v3", "IPPool")], "Calico"),
            "talos": gen("i", [("", "v1alpha1", "MachineConfig")], "Talos")}}
        # kv-a ships no entry for pool.kubevirt.io and calico no sources.yaml: their groups name nothing.
        layers = {"k8s": {"apps": "Kubernetes", "gateway.networking.k8s.io": "Gateway API"},
                  "kv-a": {"kubevirt.io": "KubeVirt", "cdi.kubevirt.io": "CDI", "snapshot.storage.k8s.io": "Kubernetes CSI external-snapshotter"},
                  "iron": {"compute.ironcore.dev": "IronCore", "storage.ironcore.dev": "IronCore"}, "cm": {"cert-manager.io": "cert-manager"},
                  "tm": {"trust.cert-manager.io": "trust-manager"}, "multus": {"k8s.cni.cncf.io": "Multus CNI"}, "talos": {"core/v1alpha1": "Talos"}}
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp, artifacts=sources_layers(tmp, layers))
            result = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
            with open(os.path.join(out, "kinds", "index.html"), encoding="utf-8") as f:
                kinds = f.read()
            with open(os.path.join(out, "catalog.json"), encoding="utf-8") as f:
                software = json.load(f)["software"]
            pool_page = os.path.isfile(os.path.join(out, "kinds", "pool.kubevirt.io", "virtualmachinepool", "index.html"))
        self.assertEqual((result.returncode, result.stdout), (0, ""))
        self.assertEqual(software, {"cdi.kubevirt.io": "CDI", "cert-manager.io": "cert-manager", "compute.ironcore.dev": "IronCore",
                                    "gateway.networking.k8s.io": "Gateway API", "k8s.cni.cncf.io": "Multus CNI", "kubevirt.io": "KubeVirt",
                                    "snapshot.storage.k8s.io": "Kubernetes CSI external-snapshotter", "storage.ironcore.dev": "IronCore",
                                    "trust.cert-manager.io": "trust-manager", "v1alpha1": "Talos"})
        headings = re.findall(r'<h([234]) id="([^"]+)">(.*?)</h[234]>', kinds)
        self.assertEqual(headings, [
            ("2", "builtin", "Kubernetes built-in APIs"), ("3", "apps", "apps"), ("3", "networking.k8s.io", "networking.k8s.io"),
            ("2", "custom", "Custom resources and other APIs"),
            ("3", "domain-cert-manager.io", "cert-manager.io · cert-manager, trust-manager"),
            ("4", "cert-manager.io", "cert-manager.io"), ("4", "trust.cert-manager.io", "trust.cert-manager.io"),
            ("3", "k8s.cni.cncf.io", "k8s.cni.cncf.io · Multus CNI"),
            ("3", "domain-ironcore.dev", "ironcore.dev · IronCore"),
            ("4", "compute.ironcore.dev", "compute.ironcore.dev"), ("4", "storage.ironcore.dev", "storage.ironcore.dev"),
            ("3", "domain-k8s.io", "k8s.io · Gateway API, Kubernetes CSI external-snapshotter"), ("4", "autoscaling.k8s.io", "autoscaling.k8s.io"),
            ("4", "gateway.networking.k8s.io", "gateway.networking.k8s.io"), ("4", "snapshot.storage.k8s.io", "snapshot.storage.k8s.io"),
            ("3", "domain-kubevirt.io", "kubevirt.io · CDI, KubeVirt"), ("4", "cdi.kubevirt.io", "cdi.kubevirt.io"), ("4", "kubevirt.io", "kubevirt.io"),
            ("4", "pool.kubevirt.io", "pool.kubevirt.io"), ("3", "projectcalico.org", "projectcalico.org"), ("3", "v1alpha1", "v1alpha1 · Talos")])
        ids = [h[1] for h in headings]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertTrue(pool_page)
        self.assertIn('href="../kinds/pool.kubevirt.io/virtualmachinepool/"', kinds)

    def test_search_matches_kind_names(self):  # CAT-29a
        home = self.page("generators")
        self.assertRegex(home, r'data-text="demo [^"]* configmap httproute[^"]*" data-tags="helm" data-name="demo"')
        self.assertRegex(home, r'data-text="plain [^"]* configmap httproute" data-tags="" data-name="plain"')

    def test_search_matches_built_for(self):  # CAT-29e
        home = self.page("generators")
        self.assertRegex(home, r'data-text="demo [^"]* configmap httproute external secrets operator" data-tags="helm" data-name="demo"')
        self.assertRegex(home, r'data-text="plain [^"]* httproute" data-tags="" data-name="plain"')  # no compatibility record

    def test_feed_stays_valid_xml_with_control_characters(self):  # CAT-18, QA-5a
        with tempfile.TemporaryDirectory() as tmp:
            out = build({"serial": 1, "generators": {"esc": {"1.0.0": record("a", description="Renders \x1b[31mred\u202e text")}}}, tmp)
            with open(os.path.join(out, "index.xml"), encoding="utf-8") as f:
                feed = f.read()
        __import__("xml.etree.ElementTree").etree.ElementTree.fromstring(feed)
        self.assertIn("<summary>Renders [31mred text</summary>", feed)

    def test_empty_index_says_so(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = build({"serial": 1, "generators": {}}, tmp)
            with open(os.path.join(out, "generators", "index.html"), encoding="utf-8") as f:  # CAT-6a
                self.assertIn(f'No generators listed yet. <a href="https://github.com/{OWNER}/registry/blob/main/docs/authors.md">Add the first one</a>', f.read())


DIAGRAMS = os.path.join(HERE, "site", "assets", "diagrams")


def svg_findings(text):
    """CAT-35a: what the CSP blocks in an inline SVG, or what loads another document."""
    found = []
    for el in ET.fromstring(text).iter():
        tag = el.tag.rsplit("}", 1)[-1]
        if tag in ("style", "script"):
            found.append(f"<{tag}>")
        for attr, value in el.attrib.items():
            attr = attr.rsplit("}", 1)[-1]
            if attr == "style" or attr.startswith("on") or (attr == "href" and not value.startswith("#")):
                found.append(f"{tag} {attr}={value}")
    return found


class Playground(unittest.TestCase):  # PG-4, PG-7, PG-9, PG-13
    """With PLAYGROUND_BUILD, a directory build.py wrote (static/ and playground.json), the
    page also runs in Chrome (browser.mjs, PG-3, PG-7 to PG-11); without it, a stand-in."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.real = os.environ.get("PLAYGROUND_BUILD")
        pg = cls.real or os.path.join(cls.tmp.name, "playground")
        if not cls.real:
            os.makedirs(os.path.join(pg, "static", "pyodide"))
            with open(os.path.join(pg, "playground.json"), "w", encoding="utf-8") as f:
                json.dump({"pyodide": "314.0.7", "kapitan": "0.36.3", "download": 9_876_543, "size": 20_000_000,
                           "examples": [{"name": "basics", "title": "Inventory basics"}]}, f)
        cls.out = build(SITE_INDEX, cls.tmp.name, playground=pg)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts):
        with open(os.path.join(self.out, *parts, "index.html"), encoding="utf-8") as f:
            return f.read()

    def css(self):
        with open(os.path.join(self.out, "style.css"), encoding="utf-8") as f:
            return f.read()

    def test_project_files_are_a_named_group(self):  # PG-31
        self.assertIn('<div id="pg-files" class="pg-files" role="group" aria-label="Project files"></div>', self.page("playground"))

    def test_link_to_the_output_on_phones(self):  # PG-29: beside the status, shown below 60rem, where the output is under the editor
        page = self.page("playground")
        self.assertRegex(page, r'<span id="pg-status"[^>]*></span>\s*<a href="#pg-out" class="button pg-jump">Go to the output</a>')
        self.assertIn('<h2 class="pg-h" id="pg-out">', page)
        css = self.css()
        self.assertIn("\n.pg-jump { display: none; }", css)
        self.assertRegex(css, r"\n@media \(max-width: 60rem\) \{ \.pg-grid \{[^}]*\} \.pg-jump \{ display: inline-flex; \} \}")

    def test_placeholders_reach_aa(self):  # CAT-54: Chrome's default placeholder grey has 3.71:1 on the dark field
        # Site-wide, here because this fixture build is the only one with the playground's page too.
        rules = re.findall(r"^([^{}\n]*::placeholder[^{}\n]*) \{ color: var\(--text-muted\); opacity: 1; \}", self.css(), re.MULTILINE)
        muted = {s.strip() for r in rules for s in r.split(",")}
        fields = {}
        for path in glob.glob(os.path.join(self.out, "**", "*.html"), recursive=True):
            with open(path, encoding="utf-8") as f:
                for tag in re.findall(r"<(?:input|textarea)\b[^>]*>", f.read()):
                    if "placeholder=" in tag:
                        fields.setdefault(re.search(r'\bid="([^"]+)"', tag).group(1), os.path.relpath(path, self.out))
        self.assertLessEqual({"search", "recipe-search", "match-version", "mastodon-server", "pg-search"}, set(fields))
        self.assertEqual(sorted(f"#{i} on {p}" for i, p in fields.items() if not {"::placeholder", f"#{i}::placeholder"} & muted), [])

    def test_start_button_names_the_download(self):  # PG-9
        page = self.page("playground")
        self.assertRegex(page, r'<button type="button" id="pg-start" class="button primary" data-size="\d+\.\d MB">Start the playground</button>')
        if not self.real:
            self.assertIn("Starting downloads about 9.9 MB from this site: Pyodide 314.0.7 and Kapitan 0.36.3", page)

    def test_only_its_own_script_before_start(self):  # PG-9: the worker and Pyodide load after the click
        page = self.page("playground")
        scripts = re.findall(r'<script[^>]*src="([^"]+)"', page)
        self.assertIn("../playground/playground.js", scripts)
        self.assertEqual([s for s in scripts if "playground" in s or "pyodide" in s], ["../playground/playground.js"])
        self.assertIn('<script type="module" src="../playground/playground.js"></script>', page)

    def test_csp_is_the_home_page_csp(self):  # PG-7
        csp = re.compile(r'Content-Security-Policy" content="([^"]*)"')
        self.assertEqual(csp.search(self.page("playground")).group(1), csp.search(self.page()).group(1))

    def test_no_inline_script_or_style(self):  # PG-7, CAT-3
        page = self.page("playground")
        self.assertNotRegex(page, r"<script(?![^>]*\bsrc=)(?![^>]*application/ld\+json)[^>]*>")
        self.assertNotIn(' style="', page)

    def test_backends_and_limits(self):  # PG-4, PG-11, PG-22
        page = self.page("playground")
        self.assertIn('<select id="pg-backend"><option value="omegaconf">omegaconf</option><option value="reclass">reclass</option></select>', page)
        self.assertIn("Not available: the reclass-rs backend, the jsonnet, helm, kustomize, CUE and external inputs", page)
        self.assertIn("The Terraform example writes Terraform JSON; terraform init, plan and apply do not run here.", page)  # PG-22
        self.assertIn("helm template output, rendered when this site was built", page)
        self.assertIn("Not compiled in your browser and not affected by your edits", page)

    def test_highlight_colours_reach_aa(self):  # PG-25: every token colour on pre's background, light and dark
        with open(os.path.join(HERE, "site", "static", "style.css"), encoding="utf-8") as f:
            css = f.read()
        colours = {n: (light, dark) for n, light, dark in re.findall(r"--([\w-]+): light-dark\((#[0-9a-f]{6}), (#[0-9a-f]{6})\);", css)}
        used = set(re.findall(r"\.token\.[^{]*\{[^}]*color: var\(--([\w-]+)\)", css))
        self.assertEqual(re.search(r"^pre \{[^}]*background: var\(--([\w-]+)\)", css, re.MULTILINE).group(1), "bg-subtle")
        self.assertEqual(used, {"text-muted", "accent", "ok", "warn"})
        for name in used:
            for theme in (0, 1):
                self.assertGreaterEqual(contrast(colours[name][theme], colours["bg-subtle"][theme]), 4.5, (name, ("light", "dark")[theme]))

    def test_build_takes_the_latest_listed_version_and_the_gate_hashes(self):  # PG-1, PG-5
        sys.path.insert(0, os.path.join(HERE, "playground"))
        try:
            import build as pgbuild
        finally:
            sys.path.pop(0)
        versions = {"1.2.0": {"digest": "a"}, "1.10.0": {"digest": "b", "yanked": "broken"}, "1.9.0": {"digest": "c"}}
        self.assertEqual(pgbuild.latest(versions), ("1.9.0", {"digest": "c"}))
        self.assertEqual(pgbuild.latest({"1.0.0": {"yanked": "x"}}), (None, None))
        version, hashes = pgbuild.gate_pins()["kapitan"]
        with open(os.path.join(HERE, "..", "sandbox", "requirements.in"), encoding="utf-8") as f:
            self.assertIn(f"=={version}", f.read())
        self.assertTrue(hashes and all(re.fullmatch(r"[0-9a-f]{64}", h) for h in hashes))

    def test_runs_in_chrome(self):  # PG-3, PG-7 to PG-11
        if not self.real:
            self.skipTest("PLAYGROUND_BUILD not set")
        subprocess.run(["node", os.path.join(HERE, "playground", "browser.mjs"), self.out], check=True)


class PlaygroundReport(unittest.TestCase):  # PG-14, AC-43
    TITLE = "Playground differs from the gate image"
    DIFF = "basics (omegaconf): differs from the Pyodide output\nkubernetes (reclass): identical, 4 files\n"

    def report(self, issues, summary):
        """Runs report with a stand-in gh that answers `issue list` with issues; returns its calls and the body."""
        with tempfile.TemporaryDirectory() as tmp:
            log, body = os.path.join(tmp, "calls"), os.path.join(tmp, "body")
            with open(os.path.join(tmp, "gh"), "w", encoding="utf-8") as f:
                f.write("#!/usr/bin/env bash\n"
                        f'printf "%s\\n" "$*" >>{shlex.quote(log)}\n'
                        f"[[ $2 == list ]] && printf %s {shlex.quote(json.dumps(issues))}\n"
                        f'while (($#)); do [[ $1 == --body-file ]] && cp -- "$2" {shlex.quote(body)}; shift; done\n'
                        "exit 0\n")
            os.chmod(os.path.join(tmp, "gh"), 0o755)
            summary_file = os.path.join(tmp, "summary.txt")
            with open(summary_file, "w", encoding="utf-8") as f:
                f.write(summary)
            env = dict(os.environ, PATH=f"{tmp}{os.pathsep}{os.environ['PATH']}", REPO=f"{OWNER}/registry", GH_TOKEN="x")
            subprocess.run([os.path.join(HERE, "playground", "report"), summary_file, "https://github.com/run/1"],
                           env=env, check=True, capture_output=True)
            with open(log, encoding="utf-8") as f:
                calls = f.read().splitlines()
            with open(body, encoding="utf-8") as f:
                return calls, f.read()

    def test_creates_the_issue_when_none_with_its_title_is_open(self):
        calls, body = self.report([{"number": 3, "title": f"{self.TITLE} (old)"}], self.DIFF)
        self.assertEqual(calls[-1], f"issue create -R {OWNER}/registry --title {self.TITLE} --body-file " + calls[-1].split()[-1])
        self.assertIn("https://github.com/run/1", body)
        self.assertIn("differs from the gate image's", body)
        self.assertIn("basics (omegaconf): differs from the Pyodide output", body)

    def test_updates_the_open_issue_with_its_title(self):
        calls, _body = self.report([{"number": 3, "title": f"{self.TITLE} (old)"}, {"number": 7, "title": self.TITLE}], self.DIFF)
        self.assertTrue(calls[-1].startswith(f"issue edit 7 -R {OWNER}/registry --body-file "), calls)
        self.assertFalse(any(c.startswith("issue create") for c in calls))

    def test_says_when_the_comparison_did_not_run_or_found_nothing(self):
        _, body = self.report([], "")
        self.assertIn("The comparison did not run", body)
        _, body = self.report([], "basics (omegaconf): identical, 3 files\n")
        self.assertIn("The comparison found no difference; a later step of the run failed", body)


class Diagrams(unittest.TestCase):
    def test_diagram_svgs(self):  # CAT-35a
        names = sorted(f.removesuffix(".dot") for f in os.listdir(DIAGRAMS) if f.endswith(".dot"))
        self.assertEqual(names, ["consuming", "listing", "overview", "release", "upstream", "withdraw"])
        self.assertEqual(names, sorted(f.removesuffix(".svg") for f in os.listdir(DIAGRAMS) if f.endswith(".svg")))
        for name in names:
            with open(os.path.join(DIAGRAMS, f"{name}.svg"), encoding="utf-8") as f:
                svg = f.read()
            with open(os.path.join(DIAGRAMS, f"{name}.dot"), encoding="utf-8") as f:
                dot = f.read()
            self.assertEqual(svg_findings(svg), [], name)
            version = re.search(r"Generated by graphviz version (\S+)", svg).group(1)
            self.assertIn(f"Rendered with Graphviz {version};", dot, name)
            self.assertLessEqual(float(re.search(r'<svg width="([\d.]+)pt"', svg).group(1)), 340, name)  # readable at 360 px
            self.assertNotRegex(re.sub(r"//.*", "", dot), r"color|#[0-9a-fA-F]{6}", name)  # CAT-35a, CAT-35b: classes, no colour
            fails = re.findall(r'<g id="[^"]+" class="(?:node|edge) fail">.*?</g>', svg, re.DOTALL)
            for group in fails:
                if "<ellipse" not in group:  # a point where failing steps meet carries no line of its own
                    self.assertIn('stroke-dasharray="', group, name)  # never colour alone
            if fails:
                self.assertRegex(svg, r">(?: |&#160;)*fails(?: |&#160;)*</text>", name)
        for bad in ("<style>text { fill: red }</style>", '<g style="fill: red"/>', "<script>alert(1)</script>", '<g onload="alert(1)"/>',
                    '<a xlink:href="https://example.org/x"/>', '<image href="//example.org/x.png"/>'):
            svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">{bad}</svg>'
            self.assertNotEqual(svg_findings(svg), [], bad)
        self.assertEqual(svg_findings('<svg xmlns="http://www.w3.org/2000/svg"><use href="#i-x"/></svg>'), [])

class InChrome(unittest.TestCase):  # AC-50, CAT-9h, CAT-25a, CAT-35c, CAT-54, CAT-71b, CAT-76, CAT-79
    """catalog/browser.mjs renders one page of every page type in Chrome. It takes the playwright-core of
    catalog/playground/package.json (npm ci there) and Chrome ($CHROME); without them the test is skipped.
    With SHOTS=<dir> it keeps the 20 screenshots of AC-50 there."""

    def test_rendered_pages(self):
        playwright = os.path.join(HERE, "playground", "node_modules", "playwright-core")
        if not (shutil.which("node") and os.path.isdir(playwright) and os.path.exists(os.environ.get("CHROME", "/usr/bin/google-chrome"))):
            self.skipTest("node, playwright-core or Chrome missing")
        # The site fixture with a kind two generators render and an image report, so every page type has a page.
        index = json.loads(json.dumps(SITE_INDEX))
        index["generators"]["plain"]["0.2.0"]["kinds"] = [{"group": "gateway.networking.k8s.io", "version": "v1", "kind": "HTTPRoute"}]
        with tempfile.TemporaryDirectory() as tmp:
            report = os.path.join(tmp, "security.json")
            with open(report, "w", encoding="utf-8") as f:
                json.dump(SECURITY, f)
            # CAT-9: a README code line and a table cell with a word wider than a phone, as the talos README has.
            wide = "factory.talos.dev/installer/376567988ad370138ad8b2698212367b8edcb69b5fd68c80be1f2ec7d603b4ba:v1.11.5"
            artifacts = os.path.join(tmp, "artifacts")
            os.mkdir(artifacts)
            artifact(os.path.join(artifacts, "demo.tar"), {"README.md": f"{README}\n```yaml\nimage: {wide}\n```\n\n| Field | Default |\n|---|---|\n| `{wide}` | none |\n"})
            out = build(index, tmp, artifacts=artifacts, security=report)
            subprocess.run(["node", os.path.join(HERE, "browser.mjs"), out, *filter(None, [os.environ.get("SHOTS")])], check=True)


class Harbour(unittest.TestCase):  # CAT-66, CAT-68, CAT-69 to CAT-69j, CAT-73b to CAT-73j: the generators and what they write
    def copy_site(self, tmp):
        for part in ("assets/harbour", "layouts/_partials"):
            shutil.copytree(os.path.join(SITE, part), os.path.join(tmp, "site", part))
        os.makedirs(os.path.join(tmp, "site", "static"))
        shutil.copy(os.path.join(SITE, "static", "harbour.css"), os.path.join(tmp, "site", "static"))
        return os.path.join(tmp, "site")

    def test_figure_is_written_from_the_recording(self):  # CAT-66, CAT-68
        with tempfile.TemporaryDirectory() as tmp:
            site = self.copy_site(tmp)
            subprocess.run([sys.executable, os.path.join(HERE, "harbour_figure.py"), site], check=True)
            for name in ("harbour.html", "live-edit.html"):
                self.assertEqual(read(site, "layouts", "_partials", name), read(PARTIALS, name), name)
        files = {"Terminal": "session.log"}
        for html in (read(PARTIALS, "harbour.html"), read(PARTIALS, "live-edit.html")):
            for title, code in panels(html):
                source = read(RUN, files.get(title, title)).rstrip("\n").split("\n")
                rows, at, gap = panel_text(code), None, None
                for row in rows:
                    if isinstance(row, tuple):
                        gap = row[1]
                        continue
                    found = source.index(row, at + 1 if at is not None else 0)  # a line of the file, in its order
                    if at is not None:
                        self.assertEqual(found - at - 1, gap or 0, (title, row))  # a fold counts the lines it leaves out
                    at, gap = found, None
        home = read(PARTIALS, "harbour.html")
        stations = re.findall(r'<h3><span class="station-n">(\d)</span>(\w+) <small>([^<]+)</small></h3><span class="who ?(\w*)">([^<]+)</span>', home)
        self.assertEqual(stations, [("1", "Inventory", "Harbour office", "", "Your project"), ("2", "Verify", "Customs gate", "hub", "kadet-hub"),
                                    ("3", "Fetch", "Crane", "hub", "kadet-hub"), ("4", "Generators", "Ship Kapitan", "kapitan", "Kapitan"),
                                    ("5", "Output", "Two islands", "kapitan", "Kapitan")])

    def test_long_commands_are_folded_at_their_flags(self):  # CAT-66n
        log = read(RUN, "session.log").split("\n")
        shown = lambda text: DIGEST.sub("sha256:" + "x" * 17, text)
        folded = 0
        for title, code in panels(read(PARTIALS, "harbour.html")):
            raw = [_unescape(re.sub(r"<[^>]+>", "", body)) for body in re.findall(r'<span class="ln cmd[^"]*">(.*?)</span>(?=<span class="(?:ln|fold)|$)', code)]
            command = []
            for line in raw:
                command.append(line)
                if line.endswith(" \\"):
                    continue
                joined = " ".join(part.removesuffix(" \\").strip(" ") for part in command)
                self.assertIn(joined, log)
                self.assertEqual(len(command) > 1, len(shown(joined)) > 100, joined)
                for row in command[1:]:
                    self.assertTrue(row.startswith("    "), row)  # the figure's hang
                    words = row.removesuffix(" \\").split()
                    self.assertTrue(len(words) == 1 or (len(words) == 2 and words[0].startswith("-")), row)  # a flag with its value, or one argument
                folded += len(command) > 1
                command = []
        self.assertGreaterEqual(folded, 3)

    def test_scene_is_drawn_by_its_generator(self):  # CAT-69, CAT-69j
        with tempfile.TemporaryDirectory() as tmp:
            site = self.copy_site(tmp)
            shutil.copy(os.path.join(HERE, "harbour_scene.py"), tmp)
            subprocess.run([sys.executable, os.path.join(tmp, "harbour_scene.py")], check=True, capture_output=True)  # asserts the gate's clearance
            for name in SCENE:
                self.assertEqual(read(site, "layouts", "_partials", name), read(PARTIALS, name), name)
            self.assertEqual(read(site, "static", "harbour.css"), read(SITE, "static", "harbour.css"))  # the block between the markers

    def test_drawings_carry_no_colour_or_style(self):  # CAT-69a, CAT-69b, CAT-69h, CAT-73b, CAT-73f, CAT-73g
        for name in SCENE:
            part = read(PARTIALS, name)
            self.assertNotRegex(part, r'\s(?:fill|stroke|stop-color)="(?!none")[^"]*"', name)
            self.assertNotRegex(part, r"<style|\sstyle=|<script|\son[a-z]+=", name)
            self.assertEqual(re.findall(r'href="(?!#)[^"]*"', part), [], name)
            for cls in {c for attr in re.findall(r'class="([^"]+)"', part) for c in attr.split()}:
                self.assertTrue(cls.startswith("h-") or cls in ("sc", "scene", "scene-wide", "scene-narrow", "crop", "spot"), (name, cls))
        for name in SPOTS:
            svg = spot(name)
            self.assertIn('aria-hidden="true"', svg[:svg.index(">")], name)
            self.assertNotIn("<text", svg, name)  # CAT-73b
            self.assertTrue(all(i.startswith("sp-") for i in re.findall(r'\sid="([^"]+)"', svg)), name)  # a page holds one; no id of the page or the scene
        wide, narrow = read(PARTIALS, "harbour-wide.html"), read(PARTIALS, "harbour-narrow.html")
        self.assertEqual(re.findall(r'\sid="([^"]+)"', wide), ["hw-ck", "hw-ct"])
        self.assertEqual(re.findall(r'\sid="([^"]+)"', narrow), ["hn", "hn-ck", "hn-ct"])

    def test_scene_classes_have_rules(self):  # CAT-69a, CAT-71b, CAT-73g: every class of the drawings is bound in a stylesheet
        for name in SCENE:
            # the spot drawings stand on pages without harbour.css
            css = read(SITE, "static", "style.css") + ("" if name == "spot.html" else read(SITE, "static", "harbour.css"))
            for cls in {c for attr in re.findall(r'class="([^"]+)"', read(PARTIALS, name)) for c in attr.split()} - HOOKS:
                self.assertRegex(css, rf"\.{re.escape(cls)}(?![\w-])", (name, cls))

    def test_ship_carries_the_two_pinned_generators(self):  # CAT-69c
        pins = re.findall(r"ghcr\.io/kadet-hub/([a-z-]+):", read(RUN, "inventory", "classes", "generators.yml"))
        self.assertEqual(pins, ["kubernetes", "terraform-aws"])
        for name in ("harbour-wide.html", "harbour-narrow.html"):
            part = read(PARTIALS, name)
            plates = re.findall(r'class="h-tx-plate"[^>]*>([^<]*)<', part)
            self.assertEqual(sorted(set(plates) & set(pins)), pins, name)  # each on its container, drawn once
            self.assertFalse(any(c.isdigit() for p in plates for c in p), plates)
            for pin in pins:
                self.assertIn(f">{pin}<", re.search(r'class="h-tx-list".*', part, re.DOTALL).group(0), name)  # and on the cargo list
            for other in ("certmanager", "cert-manager", "argocd"):
                self.assertNotIn(other, part, name)

    def test_spot_drawings(self):  # CAT-73b, CAT-73j
        for name in SPOTS:
            svg = spot(name)
            if name not in ("catalog", "generator"):  # orange reads as kadet-hub's check only on the sealed containers
                self.assertNotIn('class="h-seal', svg, name)
                self.assertNotIn('d="M-4 0l3 3 5-6"', svg, name)  # the check mark of a seal
            else:
                self.assertIn('class="h-seal', svg, name)

    def test_references(self):  # CAT-69g
        light = {value for value, _ in TOKENS.values()}
        names = sorted(os.listdir(os.path.join(HERE, "..", "docs", "specs", "harbour")))
        self.assertEqual(names, ["README.md", "mark.svg", "scene-narrow.svg", "scene-wide.svg"] + [f"spot-{n}.svg" for n in sorted(SPOTS)])
        for name in names[1:]:
            svg = read(HERE, "..", "docs", "specs", "harbour", name)
            self.assertNotRegex(svg, r"<script|\son[a-z]+=|<style", name)
            self.assertEqual(re.findall(r'href="(?!#)[^"]*"', svg), [], name)
            self.assertEqual(set(re.findall(r'\sstyle="([^"]*)"', svg)) - {"mix-blend-mode:multiply"}, set(), name)
            if name != "mark.svg":  # the mark keeps the favicon's colours (CAT-61)
                self.assertEqual({c.lower() for c in re.findall(r"#[0-9a-fA-F]{6}\b", svg)} - light, set(), name)

    def test_motion_changes_transform_and_opacity_only(self):  # CAT-69f, CAT-71b, CAT-73e
        style = read(SITE, "static", "style.css")
        used = set(re.findall(r"animation: ([\w-]+)", style)) - {"none"}
        self.assertLessEqual(used, set(re.findall(r"@keyframes ([\w-]+)", style)))  # the spot drawings' pages load no harbour.css
        css = style + read(SITE, "static", "harbour.css")
        for name, frames in re.findall(r"@keyframes ([\w-]+) \{(.*?\})\s*\}", css, re.DOTALL):
            if name.startswith(("hb-", "hw-", "hn-", "sp-")):
                props = set(re.findall(r"([\w-]+):", frames)) - {"animation-timing-function"}
                self.assertLessEqual(props, {"transform", "opacity"}, name)
        for sel, value in re.findall(r"([^{}]+)\{[^}]*transition: ([^;]+);", css):
            if re.search(r"\.(h-|scene|station|harbour)", sel):
                self.assertRegex(value, r"^(transform|opacity)\b", sel)
        motion = re.search(r"@media \(prefers-reduced-motion: no-preference\) \{(.*?)\n\}", css, re.DOTALL).group(1)
        for sel, decl in re.findall(r"\n\s*([^{}]+?) \{ animation: ([^;]+);", motion):
            self.assertIn(".spot", sel)
            name, duration, delay = re.match(r"([\w-]+) ([.\d]+)s ([.\d]+)s", decl).groups()
            self.assertNotIn("infinite", decl, sel)
            self.assertLessEqual(float(duration) + float(delay), 2.5, sel)  # at rest by 2.5 s
        self.assertNotRegex(css.replace(motion, ""), r"\.spot [^{]*\{[^}]*animation:")


def built_for(software, version):
    return {"software": software, "version": version, "source": f"https://example.org/{version}"}


# CAT-34: listed versions built for one or two products, an older upstream version, markup in a software name,
# a yanked and an unrecorded version, a generator without records and one without a listed version.
EVIL = '<script>alert(9)</script> "Q" & co'
CM, TM = built_for("cert-manager", "1.21.2"), built_for("trust-manager", "0.25.0")
MATCH_INDEX = {"serial": 3, "generators": {
    "certmanager": {"1.0.1": dict(record("a"), compatibility=[CM, TM]), "1.0.0": dict(record("b"), compatibility=[CM, TM, CM]),
                    "0.9.0": dict(record("c"), compatibility=[built_for("cert-manager", "1.19.4"), built_for(EVIL, "1")]),
                    "0.8.0": dict(record("d", yanked="broken"), compatibility=[built_for("cert-manager", "1.18.0")]), "0.7.0": record("e")},
    "kube": {"2.0.0": dict(record("f"), compatibility=[built_for("Kubernetes", "1.37.1"), CM])},
    "bare": {"1.0.0": record("g")},
    "gone": {"1.0.0": dict(record("h", yanked="entry removed"), compatibility=[built_for("Gone", "1.0.0")])},
}}


class Match(unittest.TestCase):  # CAT-34
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build(MATCH_INDEX, cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts):
        with open(os.path.join(self.out, *parts, "index.html"), encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def table(html):
        """(link, name, built for as text) of every row of the versions table."""
        start = html.index('<table class="built">')
        rows = re.findall(r'<tr><th scope="row"><a href="([^"]+)">([^<]+)</a></th><td>(.*?)</td></tr>', html[start:html.index("</table>", start)])
        return [(href, name, _unescape(re.sub(r"<[^>]+>", "", cell.replace("<br>", ", ")))) for href, name, cell in rows]

    @staticmethod
    def selector(html):
        """{software: suggested versions} of the selector, in the order of its options."""
        form = html[html.index('<form class="match-form" hidden>'):html.index("</form>")]
        lists = dict(re.findall(r'<datalist id="(match-[0-9]+)">(.*?)</datalist>', form))
        return {_unescape(s): re.findall(r'<option value="([^"]*)">', lists[i])
                for i, s in re.findall(r'<option data-list="(match-[0-9]+)">([^<]*)</option>', form)}

    def test_versions_table_without_javascript(self):  # CAT-34
        html = self.page("generators", "certmanager")
        self.assertIn('<thead><tr><th scope="col">Version</th><th scope="col">Built for (schema-checked)</th></tr></thead>', html)
        self.assertEqual(self.table(html), [
            ("#v1.0.1", "1.0.1", "cert-manager 1.21.2, trust-manager 0.25.0"),
            ("#v1.0.0", "1.0.0", "cert-manager 1.21.2, trust-manager 0.25.0"),
            ("#v0.9.0", "0.9.0", f"cert-manager 1.19.4, {EVIL} 1"),
            ("#v0.7.0", "0.7.0", "not recorded")])  # the yanked 0.8.0 is left out
        self.assertIn('id="v0.8.0"', html)  # and stays in the list below
        self.assertLess(html.index('<form class="match-form" hidden>'), html.index('<table class="built">'))  # hidden without JavaScript
        self.assertLess(html.index('<table class="built">'), html.index('id="v1.0.1"'))
        bare = self.page("generators", "bare")
        self.assertEqual(self.table(bare), [("#v1.0.0", "1.0.0", "not recorded")])
        self.assertNotIn("match-form", bare)  # nothing to select
        self.assertNotIn('class="built"', self.page("generators", "gone"))

    def test_selector_one_product_at_a_time(self):  # CAT-34a
        html = self.page("generators", "certmanager")
        self.assertIn('<label for="match-software">I run</label>', html)
        self.assertEqual(self.selector(html), {EVIL: ["1"], "cert-manager": ["1.21.2", "1.19.4"], "trust-manager": ["0.25.0"]})
        self.assertEqual(list(self.selector(html)), [EVIL, "cert-manager", "trust-manager"])
        self.assertEqual(html.count('<span data-software="cert-manager" data-version="1.21.2">cert-manager 1.21.2</span>'), 2)

    def test_software_names_are_escaped(self):  # CAT-34a, CAT-3
        escaped = "&lt;script&gt;alert(9)&lt;/script&gt; &#34;Q&#34; &amp; co"
        for html in (self.page("generators", "certmanager"), self.page("compatibility")):
            self.assertNotIn("<script>alert(9)", html)
            self.assertIn(f'<span data-software="{escaped}" data-version="1">{escaped} 1</span>', html)
            self.assertIn(f'<option data-list="match-0">{escaped}</option>', html)
        with open(os.path.join(HERE, "site", "static", "site.js"), encoding="utf-8") as f:
            self.assertNotRegex(f.read(), r"innerHTML|outerHTML|insertAdjacentHTML|document\.write")

    def test_compatibility_page_selector(self):  # CAT-34c, CAT-26
        html = self.page("compatibility")
        self.assertLess(html.index('<table class="compat">'), html.index('<h2 id="built-for">'))
        self.assertLess(html.index('<h2 id="built-for">'), html.index('<table class="built">'))
        both = "cert-manager 1.21.2, trust-manager 0.25.0"
        self.assertEqual(self.table(html), [
            ("../generators/bare/#v1.0.0", "bare 1.0.0", "not recorded"),
            ("../generators/certmanager/#v1.0.1", "certmanager 1.0.1", both),
            ("../generators/certmanager/#v1.0.0", "certmanager 1.0.0", both),
            ("../generators/certmanager/#v0.9.0", "certmanager 0.9.0", f"cert-manager 1.19.4, {EVIL} 1"),
            ("../generators/certmanager/#v0.7.0", "certmanager 0.7.0", "not recorded"),
            ("../generators/kube/#v2.0.0", "kube 2.0.0", "Kubernetes 1.37.1, cert-manager 1.21.2")])
        self.assertEqual(self.selector(html), {EVIL: ["1"], "Kubernetes": ["1.37.1"], "cert-manager": ["1.21.2", "1.19.4"],
                                               "trust-manager": ["0.25.0"]})

    def test_seo(self):  # CAT-11d over the new markup
        result = subprocess.run([sys.executable, "-I", SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_consumer_docs_lookup(self):  # CAT-34d
        with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:
            doc = f.read()
        start = doc.index("\n## Picking a version by what it is built for\n")
        section = doc[start:doc.index("\n## ", start + 1)]
        command = re.search(r"```sh\ncurl -fsSL https://kadet-hub\.org/catalog\.json \| (jq .*?)\n```", section, re.DOTALL).group(1)
        result = subprocess.run(shlex.split(command) + [os.path.join(self.out, "catalog.json")], capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout, f"1.0.1 sha256:{'a' * 64}\n1.0.0 sha256:{'b' * 64}\n")  # not the yanked 0.8.0
        recipe = json.loads(re.search(r"```json\n(.*?)\n```", section, re.DOTALL).group(1))
        (name, datasource), = recipe["customDatasources"].items()
        self.assertEqual(datasource["defaultRegistryUrlTemplate"], "https://kadet-hub.org/catalog.json")
        self.assertEqual([m["datasourceTemplate"] for m in recipe["customManagers"]], [f"custom.{name}"])
        self.assertIn({"matchDatasources": ["docker"], "matchPackageNames": ["ghcr.io/kadet-hub/certmanager"], "enabled": False},
                      recipe["packageRules"])
        self.assertIn("not signed", section)
        self.assertIn("(specs/consumers.md)", section)  # CON-2


class ListedRecipe(unittest.TestCase):  # CAT-38 to CAT-38b
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build(LISTED_INDEX, cls.tmp.name, recipe_layers(os.path.join(cls.tmp.name, "artifacts")))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts, name="index.html"):
        with open(os.path.join(self.out, *parts, name), encoding="utf-8") as f:
            return f.read()

    def snippet(self, page, id):
        return code(re.search(rf'<pre id="{id}"><code>(.*?)</code></pre>', page, re.DOTALL).group(1))

    def test_page_from_the_artifact(self):  # CAT-38: README sections, chart, level and generators of the latest listed version
        page = self.page("recipes", "cert-manager")
        self.assertIn("<title>cert-manager on Kubernetes, matched to its chart object by object</title>", page)  # same URL and content page
        self.assertIn(f"<li>Source chart: <code>{ARTIFACT_CHART}</code></li>", page)
        self.assertNotIn("v1.21.2", page)  # main's chart
        self.assertIn(f'<li>Generators: <a href="../../generators/kubernetes/#v1.7.1">kubernetes 1.7.1</a> '
                      f'<code class="digest sha"><span>sha256:{"e" * 32}</span><span>{"e" * 32}</span></code></li>', page)
        self.assertIn("<td><code>webhook.timeoutSeconds</code></td>", page)
        self.assertNotIn("alert(8)</script>", page)  # raw HTML is dropped
        self.assertIn('<a href="#v1.1.0"><code>1.1.0</code></a>, published <time datetime="2026-10-26T15:53:43Z">2026-10-26</time></li>', page)
        self.assertRegex(page, r"(?s)Proof level</a>: <code>deploys</code>, compared with the chart by the kadet-hub/recipes CI</li>\n"
                               r"<li><code>renders</code> passed in the <a href=\"https://github.com/kadet-hub/registry/actions/runs/42\">release run</a> "
                               r"of <time datetime=\"2026-10-10T08:00:00Z\">2026-10-10</time> with check 0.11.0, kind v0.33.0</li>\n"
                               r"<li>Output capabilities: <code>admission-webhook</code></li>")
        # CAT-7: no shortcode runs, relative links point into the source tree at source.sha.
        self.assertIn("Derived from the chart {{&lt; nonexistent &gt;}}.", page)
        self.assertIn("{{% nonexistent %}}", page)
        self.assertIn(f'<a href="https://github.com/{OWNER}/recipes/blob/{RECIPE_SHA}/cert-manager/tests/values.yaml">the values</a>', page)
        self.assertIn(f'<a href="https://github.com/{OWNER}/recipes/tree/{RECIPE_SHA}/cert-manager" data-goatcounter-click="source-repo/recipes/cert-manager">kadet-hub/recipes</a>', page)
        self.assertNotIn(CHART_RECIPE_SHA, page)
        self.assertNotIn("vendor", os.listdir(os.path.join(self.out, "recipes", "cert-manager")))
        md = self.page("recipes", "cert-manager", name="index.md")
        self.assertIn(f"\n- Latest version: 1.1.0, published 2026-10-26\n- Source chart: {ARTIFACT_CHART}\n"
                      "- Proof level: deploys, compared with the chart by the kadet-hub/recipes CI\n"
                      "- renders passed in the release run of 2026-10-10 with check 0.11.0, kind v0.33.0: https://github.com/kadet-hub/registry/actions/runs/42\n"
                      "- Output capabilities: admission-webhook\n- Inventory backends: omegaconf\n- Generators: kubernetes 1.7.1", md)
        self.assertNotIn("without Bitnami", self.page("recipes", "valkey"))

    def test_backends(self):  # CAT-38, REC-18: the record's inventory backends, none for a record without them
        self.assertIn('<li>Output capabilities: <code>admission-webhook</code></li>\n<li><a href="../../glossary/#inventory-backend">Inventory backends</a>: <code>omegaconf</code></li>',
                      self.page("recipes", "cert-manager"))
        self.assertNotIn("Inventory backends", self.page("recipes", "valkey"))
        self.assertNotIn("Inventory backends", self.page("recipes", "valkey", name="index.md"))

    def test_fetch_inventory_and_verification(self):  # CAT-38, CON-4, CON-5
        page = self.page("recipes", "cert-manager")
        self.assertEqual(self.snippet(page, "fetch"), "parameters:\n  kapitan:\n    dependencies:\n      - type: oci\n"
                         f"        source: ghcr.io/{OWNER}/recipes/cert-manager:1.1.0@sha256:{'b' * 64}\n"
                         "        output_path: inventory/classes/recipes/cert-manager")
        self.assertEqual(self.snippet(page, "verify"), f"gh attestation verify \\\n  oci://ghcr.io/{OWNER}/recipes/cert-manager@sha256:{'b' * 64} \\\n"
                         f"  --owner {OWNER} \\\n  --cert-identity {IDENTITY}")
        self.assertIn(f'<a href="https://github.com/{OWNER}/registry/blob/main/docs/consumers.md#verifying-by-hand">Verifying by hand</a>', page)
        self.assertEqual(self.snippet(page, "policy"), 'output_capabilities:\n  "compiled/<target>/*": [admission-webhook]')
        self.assertIn("This is <code>fetch/targets/recipes.yml</code> for version 1.1.0:", page)
        self.assertNotIn("type: git", page)
        md = self.page("recipes", "cert-manager", name="index.md")
        self.assertIn(f"\n```yaml\n{self.snippet(page, 'fetch')}\n```\n", md)
        self.assertIn(f"\n```sh\n{self.snippet(page, 'verify')}\n```\n", md)
        self.assertIn('\n```yaml\noutput_capabilities:\n  "compiled/<target>/*": [admission-webhook]\n```\n', md)
        self.assertIn("pins the recipe by version", page)
        self.assertNotIn('id="pull"', page)
        self.assertIn("This verifies the attestation of the recipe:", page)
        # The workflow adds an included recipe (CON-7); a local compile pulls it, and both verify it (REC-16, CON-6).
        page = self.page("recipes", "external-dns-powerdns")
        self.assertEqual(re.findall(r"source: (\S+)\n", self.snippet(page, "fetch") + "\n"),
                         [f"ghcr.io/{OWNER}/recipes/external-dns-powerdns:1.0.0@sha256:{'4' * 64}"])
        self.assertIn("<p>Version 1.0.0 includes powerdns 1.0.0. The consumer workflow adds the included recipes", page)
        pull = ('tmp=$(mktemp -d)\n'
                f'oras pull -o "$tmp" ghcr.io/{OWNER}/recipes/powerdns@sha256:{"5" * 64}\n'
                'mkdir -p inventory/classes/recipes/powerdns\n'
                'tar -xf "$tmp/powerdns.tar" -C inventory/classes/recipes/powerdns --no-same-owner')
        self.assertEqual(self.snippet(page, "pull"), pull)
        self.assertEqual(re.findall(r"oci://(\S+)", self.snippet(page, "verify")),
                         [f"ghcr.io/{OWNER}/recipes/external-dns-powerdns@sha256:{'4' * 64}", f"ghcr.io/{OWNER}/recipes/powerdns@sha256:{'5' * 64}"])
        self.assertIn("This verifies the attestation of the recipe and of the recipes it includes:", page)
        md = self.page("recipes", "external-dns-powerdns", name="index.md")
        self.assertIn(f"\n```yaml\n{self.snippet(page, 'fetch')}\n```\n\nexternal-dns-powerdns 1.0.0 includes powerdns 1.0.0. ", md)
        self.assertIn(f"\n```sh\n{pull}\n```\n", md)
        self.assertIn("<li>No <code>renders</code> result in the release run's record</li>", page)  # a scan record without it
        self.assertIn("<li>Output capabilities: none</li>", page)
        self.assertNotIn('id="policy"', page)

    def test_yanked_versions_and_generators(self):  # CAT-38: the reason and no fetch inventory entry
        page = self.page("recipes", "cert-manager")
        versions = page[page.index('<h2 id="s-versions">Versions</h2>'):]
        self.assertLess(versions.index('id="v1.1.0"'), versions.index('id="v1.0.0"'))
        whole = f'<code class="digest sha"><span>sha256:{"a" * 32}</span><span>{"a" * 32}</span></code>'  # CAT-64a
        self.assertIn(f'<li id="v1.0.0"><code>1.0.0</code>, <time datetime="2026-10-26T15:53:43Z">2026-10-26</time>: {whole}'
                      f'<span class="warning">{WARNING}Yanked: wrong CRDs</span></li>', versions)
        self.assertEqual(page.count(whole), 1)
        self.assertIn(f"\n## Versions\n\n- 1.1.0, 2026-10-26: sha256:{'b' * 64}\n- 1.0.0, 2026-10-26: sha256:{'a' * 64}; yanked: wrong CRDs\n",
                      self.page("recipes", "cert-manager", name="index.md"))
        page = self.page("recipes", "valkey")
        reason = "pins the generator kubernetes 1.9.0, which is yanked: renders a broken Service"
        self.assertIn(f'<p class="warning">{WARNING}Version 1.0.0 {reason}</p>', page)
        self.assertIn(f'<br><span class="warning">{WARNING}P{reason[1:]}</span></li>', page)
        self.assertNotIn('<pre id="fetch">', page)
        self.assertNotIn('<pre id="verify">', page)
        self.assertNotIn(f"recipes/valkey:1.0.0@sha256:{'3' * 64}", page)
        md = self.page("recipes", "valkey", name="index.md")
        self.assertIn(f"\n## Fetching it\n\nVersion 1.0.0 {reason}\n\nThe consumer workflow rejects", md)
        self.assertNotIn("```yaml\nparameters:", md)

    def test_all_versions_yanked(self):  # CAT-38: no version to read, so the page stays built from main
        page = self.page("recipes", "mysql")
        self.assertIn(f"ref: {CHART_RECIPE_SHA}\n", self.snippet(page, "fetch"))
        self.assertIn("Until this recipe is published as an OCI artifact", page)
        self.assertNotIn("Latest version", page)
        self.assertIn(f'<span class="warning">{WARNING}Yanked: entry removed</span></li>', page)
        self.assertFalse(os.path.exists(os.path.join(self.out, "recipes", "no-page")))  # no content page, no page
        page = self.page("recipes", "miniflux")  # unlisted
        self.assertNotIn(">Versions</h2>", page)
        self.assertIn("        subdir: miniflux\n", self.snippet(page, "fetch"))

    def test_layer_missing_fails_the_build(self):  # CAT-38, CAT-37a
        for case, layers in (("missing", {k: v for k, v in LAYERS.items() if k != "valkey"}),
                             ("escapes", dict(LAYERS, valkey=dict(VALKEY_RECIPE_FILES, **{"../../escaped.yml": "x"})))):
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp:
                with self.assertRaises(subprocess.CalledProcessError) as failed:
                    build(LISTED_INDEX, tmp, recipe_layers(os.path.join(tmp, "artifacts"), layers), capture=True)
                self.assertIn(f"::error::recipes: valkey: {tmp}/artifacts/recipes/valkey.tar not unpacked", failed.exception.stdout)

    def test_build_fetches_the_layer_by_digest(self):  # CAT-38: the online build with curl, git, gh and oras faked
        shims = {"curl": 'while (($#)); do case $1 in -o) out=$2; shift;; https://*) url=$1;; esac; shift; done\n'
                         'echo "$url" >>"$LOG"\n'
                         'case $url in\n'
                         '  https://raw.githubusercontent.com/*/recipes/*/*) cp "$RECIPES/inventory/classes/recipes/${url#https://raw.githubusercontent.com/*/recipes/*/}" "$out";;\n'
                         '  *) exit 22;;\n'
                         'esac\n',
                 "git": 'printf "%s\\trefs/heads/main\\n" "$RECIPES_SHA"\n',
                 "gh": "exit 1\n",
                 "oras": 'ref=${!#}; echo "oras $1 $ref" >>"$LOG"\n'
                         'case $1 in\n'
                         '  manifest) printf \'{"artifactType": "%s", "layers": [{"digest": "sha256:%s"}]}\' "$ORAS_TYPE" "$(printf "f%.0s" {1..64})";;\n'
                         '  blob) while (($#)); do case $1 in --output) out=$2; shift;; esac; shift; done\n'
                         '        name=${ref#ghcr.io/*/recipes/}; cp "$LAYERS/recipes/${name%@*}.tar" "$out";;\n'
                         'esac\n'}
        index = {"serial": 1, "generators": {}, "recipes": {"cert-manager": LISTED_INDEX["recipes"]["cert-manager"]}}
        for artifact_type in ("application/vnd.kadet-hub.recipe.v1", "application/vnd.kadet-hub.generator.v1"):
            with self.subTest(artifact_type), tempfile.TemporaryDirectory() as tmp:
                os.mkdir(os.path.join(tmp, "bin"))
                for name, script in shims.items():
                    with open(os.path.join(tmp, "bin", name), "w", encoding="utf-8") as f:
                        f.write("#!/usr/bin/env bash\n" + script)
                    os.chmod(os.path.join(tmp, "bin", name), 0o755)
                recipes, log = os.path.join(tmp, "recipes"), os.path.join(tmp, "fetch.log")
                recipe_classes(os.path.join(recipes, "inventory", "classes"))
                with open(os.path.join(tmp, "index.json"), "w", encoding="utf-8") as f:
                    json.dump(index, f)
                env = dict(os.environ, OWNER=OWNER, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], LOG=log, RECIPES=recipes,
                           RECIPES_SHA=CHART_RECIPE_SHA, ORAS_TYPE=artifact_type, LAYERS=recipe_layers(os.path.join(tmp, "layers")))
                env.pop("CATALOG_OFFLINE", None)
                p = subprocess.run([os.path.join(HERE, "build"), os.path.join(tmp, "index.json"), os.path.join(tmp, "out")], env=env, capture_output=True, text=True, check=False)
                with open(log, encoding="utf-8") as f:
                    fetched = f.read()
                self.assertIn(f"oras manifest ghcr.io/{OWNER}/recipes/cert-manager@sha256:{'b' * 64}\n", fetched)  # 1.1.0, not the yanked 1.0.0
                self.assertNotIn("/cert-manager/", fetched)  # nothing from main
                if artifact_type.endswith("generator.v1"):
                    self.assertEqual(p.returncode, 1)
                    self.assertIn(f"::error::recipes: ghcr.io/{OWNER}/recipes/cert-manager@sha256:{'b' * 64} not fetched", p.stdout)
                    continue
                self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
                self.assertIn(f"/{OWNER}/recipes/{CHART_RECIPE_SHA}/valkey/README.md\n", fetched)  # unlisted: from main
                self.assertIn(f"oras blob ghcr.io/{OWNER}/recipes/cert-manager@sha256:{'f' * 64}\n", fetched)
                with open(os.path.join(tmp, "out", "recipes", "cert-manager", "index.html"), encoding="utf-8") as f:
                    self.assertIn(f"<li>Source chart: <code>{ARTIFACT_CHART}</code></li>", f.read())

    def test_index_shows_the_latest_version(self):  # CAT-38a
        index = self.page("recipes")
        self.assertRegex(index, r'recipes/cert-manager/">.*?Proof level: <code>deploys</code>, version <code>1\.1\.0</code></p></li>')
        self.assertRegex(index, r'recipes/valkey/">.*?Proof level: <code>deploys</code>, version <code>1\.0\.0</code></p></li>')
        self.assertRegex(index, r'recipes/miniflux/">.*?Proof level: <code>deploys</code></p></li>')  # unlisted
        self.assertRegex(index, r'recipes/mysql/">.*?Proof level: <code>deploys</code></p></li>')  # every version yanked

    def test_catalog_json(self):  # CAT-38b
        with open(os.path.join(self.out, "catalog.json"), encoding="utf-8") as f:
            data = json.load(f)
        recipes = {r["name"]: r for r in data["recipes"]}
        self.assertEqual(list(recipes), ["cert-manager", "external-dns-powerdns", "mysql", "no-page", "powerdns", "valkey"])
        fields = ("version", "digest", "yanked", "level", "chart", "generators")
        self.assertEqual([{k: v[k] for k in fields} for v in recipes["cert-manager"]["versions"]], [
            {"version": "1.1.0", "digest": "sha256:" + "b" * 64, "yanked": None, "level": "deploys",
             "chart": {"repo": "quay.io/jetstack/charts/cert-manager", "version": "v1.22.0", "digest": "sha256:" + "c" * 64},
             "generators": [{"name": "kubernetes", "version": "1.7.1", "digest": "sha256:" + "e" * 64, "yanked": None}]},
            {"version": "1.0.0", "digest": "sha256:" + "a" * 64, "yanked": "wrong CRDs", "level": "deploys",
             "chart": {"repo": "quay.io/jetstack/charts/cert-manager", "version": "v1.22.0", "digest": "sha256:" + "c" * 64},
             "generators": [{"name": "kubernetes", "version": "1.7.0", "digest": "sha256:" + "d" * 64, "yanked": None}]}])
        self.assertEqual(recipes["cert-manager"]["description"], "The cert-manager recipe 1.1.0.")  # the latest listed version's
        self.assertEqual(recipes["valkey"]["versions"][0]["generators"][0]["yanked"], "renders a broken Service")
        self.assertIsNone(recipes["powerdns"]["versions"][0]["chart"])
        self.assertEqual(recipes["mysql"]["description"], "The mysql recipe 1.0.0.")  # every version yanked: the newest

    def test_not_counted_with_generators(self):  # CAT-38b
        home = self.page("generators")
        self.assertEqual(re.findall(r'data-name="([^"]+)"', home), ["kubernetes"])
        self.assertRegex(home, r'data-tag="helm"[^>]*>.*?helm <span class="count">\(1\)</span>')
        self.assertNotIn("Certificate", self.page("kinds"))
        self.assertEqual(re.findall(r'<tr id="([^"]+)">', self.page("compatibility")), ["kubernetes"])

    def test_digests_and_warnings(self):  # CAT-64, CAT-64a, CAT-59c
        self.assertGreater(digests_shown(self, self.out), 3)
        self.assertGreater(warnings_open_with_the_icon(self, self.out), 1)

    def test_seo(self):  # CAT-11d over the new markup
        result = subprocess.run([sys.executable, "-I", SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_consumer_docs_lookup(self):  # CAT-38b, as CAT-34d
        with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:
            doc = f.read()
        command = re.search(r"```sh\ncurl -fsSL https://kadet-hub\.org/catalog\.json \| (jq [^`]*?\.recipes\[\].*?)\n```", doc, re.DOTALL).group(1)
        for name, expected in (("cert-manager", f"1.1.0 sha256:{'b' * 64}\n"), ("valkey", "")):  # not the yanked 1.0.0; valkey pins a yanked generator
            result = subprocess.run(shlex.split(command.replace("cert-manager", name)) + [os.path.join(self.out, "catalog.json")],
                                    capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout, expected)
        self.assertIn("A recipe digest needs the same check against\nthe index's `recipes` (CON-5).", doc)


# CAT-40: uptime-kuma listed, as in the release build.
QUICKSTART_INDEX = {"serial": 5, "generators": {"kubernetes": {"1.7.0": record("d")}},
                    "recipes": {"uptime-kuma": {"1.0.0": recipe_record("uptime-kuma", "8")}}}
UPTIME_KUMA_FILES = dict(NEW_RECIPES)["uptime-kuma"]


class Quickstart(unittest.TestCase):  # CAT-40
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = build(QUICKSTART_INDEX, cls.tmp.name, recipe_layers(os.path.join(cls.tmp.name, "artifacts"), {"uptime-kuma": UPTIME_KUMA_FILES}))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts):
        with open(os.path.join(self.out, *parts, "index.html"), encoding="utf-8") as f:
            return f.read()

    @staticmethod
    def snippets(page):
        return [(i, code(t)) for i, t in re.findall(r'<pre id="([^"]+)"><code>(.*?)</code></pre>', page, re.DOTALL)]

    def test_commands(self):  # every command in order; the manual run on kind is redone when this list changes
        page = self.page("quickstart")
        recipe = dict(self.snippets(self.page("recipes", "uptime-kuma")))
        digest = "sha256:" + "8" * 64
        fetch = ("parameters:\n  kapitan:\n    dependencies:\n      - type: oci\n"
                 f"        source: ghcr.io/{OWNER}/recipes/uptime-kuma:1.0.0@{digest}\n        output_path: inventory/classes/recipes/uptime-kuma")
        self.assertEqual(self.snippets(page), [
            ("cluster", "kind create cluster --name quickstart-uptime-kuma"),
            ("install", "uv tool install --python 3.13 --with omegaconf==2.4.0.dev4 --with oras 'kapitan[omegaconf,reclass-rs]==0.36.3'"),
            ("project", ("mkdir -p uptime-kuma/fetch/targets uptime-kuma/inventory/targets\ncd uptime-kuma\n"
                         "cat > .kapitan <<'EOF'\nglobal:\n  inventory-backend: omegaconf\nEOF")),
            ("fetch", f"cat > fetch/targets/recipes.yml <<'EOF'\n{fetch}\nEOF"),
            ("target", f"cat > inventory/targets/uptime-kuma.yml <<'EOF'\n{recipe['include']}\nEOF"),
            ("verify", f"gh attestation verify \\\n  oci://ghcr.io/{OWNER}/recipes/uptime-kuma@{digest} \\\n  --owner {OWNER} \\\n  --cert-identity {IDENTITY}"),
            ("compile", "kapitan compile --inventory-path fetch --fetch --output-path .\nkapitan compile --fetch"),
            ("apply", ("kubectl create namespace uptime-kuma\nkubectl apply -R -f compiled/uptime-kuma\n"
                       "kubectl -n uptime-kuma rollout status statefulset/uptime-kuma --timeout=5m")),
            ("open", "kubectl -n uptime-kuma port-forward service/uptime-kuma 3001:3001"),
            ("cleanup", "kind delete cluster --name quickstart-uptime-kuma")])
        # The recipe page's own snippets (CAT-37c, CAT-38), and the install command of docs/consumers.md with oras.
        self.assertEqual((recipe["fetch"], recipe["verify"], recipe["commands"], recipe.get("pull")),
                         (fetch, dict(self.snippets(page))["verify"], dict(self.snippets(page))["compile"],
                          dict(self.snippets(page)).get("pull")))  # uptime-kuma includes no recipe (CON-7)
        self.assertTrue(recipe["include"].startswith("classes:\n  - recipes.uptime-kuma\n"))
        with open(os.path.join(HERE, "..", "docs", "consumers.md"), encoding="utf-8") as f:
            install = re.search(r"```sh\n(uv tool install [^\n]*)\n```", f.read()).group(1)
        self.assertEqual(install.replace(" 'kapitan", " --with oras 'kapitan"), dict(self.snippets(page))["install"])
        self.assertIn(f'<a href="https://github.com/{OWNER}/registry/blob/main/docs/consumers.md#verifying-a-recipe-by-hand">', page)
        # CAT-42 on the quickstart and on a listed recipe's verify command.
        self.assertIn('data-copy="fetch" aria-label="Copy fetch inventory" data-goatcounter-click="copy-fetch-inventory/quickstart"', page)
        self.assertIn('data-copy="verify" aria-label="Copy verify command" data-goatcounter-click="copy-verify/quickstart"', page)
        self.assertIn('data-goatcounter-click="copy-verify/recipes/uptime-kuma"', self.page("recipes", "uptime-kuma"))

    def test_readme(self):  # CAT-56 to CAT-56b
        with open(os.path.join(HERE, "..", "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("(https://kadet-hub.org/playground/)", readme.split("\n## ", 1)[0])
        page = dict(self.snippets(self.page("quickstart")))
        blocks = re.findall(r"```sh\n(.*?)\n```", readme, re.DOTALL)
        self.assertIn(page["install"], blocks)
        self.assertIn(page["compile"], blocks)
        self.assertNotRegex(readme, r"ghcr\.io/kadet-hub/recipes/[^\s`]*@sha256:[0-9a-f]{64}")
        table = re.search(r"(?m)^\|[^\n]*\| Helm \|[^\n]*\n\|[-| ]+\|\n((?:\|[^\n]*\|\n)+)", readme)
        self.assertIsNotNone(table)
        for row in table.group(1).splitlines():
            guides = re.findall(r"\(https://kadet-hub\.org/guides/([a-z0-9-]+)/\)", row)
            self.assertTrue(guides, row)
            for guide in guides:
                self.assertTrue(os.path.isfile(os.path.join(HERE, "site", "content", "guides", f"{guide}.md")), guide)

    def test_without_a_usable_version(self):  # CAT-40: the latest version pins a yanked generator
        index = dict(QUICKSTART_INDEX, generators={"kubernetes": {"1.7.0": record("d", yanked="renders a broken Service")}})
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp, recipe_layers(os.path.join(tmp, "artifacts"), {"uptime-kuma": UPTIME_KUMA_FILES}))
            with open(os.path.join(out, "quickstart", "index.html"), encoding="utf-8") as f:
                page = f.read()
        self.assertIn(f'<p class="warning">{WARNING}The uptime-kuma recipe has no version this page can pin right now. '
                      'Its <a href="../recipes/uptime-kuma/">recipe page</a> says why.</p>', page)
        self.assertNotIn("<pre", page)
        self.assertIn(">Coming from Helm?</h2>", page)

    def test_try(self):  # CAT-85, CAT-85a; demo/check runs these commands
        page = self.page("try")
        demo = os.path.join(HERE, "..", "demo")
        commit = subprocess.run(["git", "-C", demo, "log", "-1", "--format=%H", "--", "."], capture_output=True, text=True, check=True).stdout.strip()
        image = re.search(r"(?m)^KAPITAN_IMAGE=(docker\.io/kapicorp/kapitan:\S+@sha256:[0-9a-f]{64})$", read(demo, "image.env")).group(1)
        command = f'--entrypoint uvx {image} --from "https://github.com/{OWNER}/registry/archive/{commit}.tar.gz#subdirectory=demo" kadet-try'
        self.assertEqual(self.snippets(page), [
            ("run", f"docker run --rm -it {command}"),
            ("value", "5Gi"),
            ("diff", "-            storage: 1Gi\n+            storage: 5Gi"),
            ("cluster", "kind create cluster --name kadet-try"),
            ("apply", (f"kubectl create namespace uptime-kuma\ndocker run --rm {command} --manifests | kubectl apply -f -\n"
                       "kubectl -n uptime-kuma rollout status statefulset/uptime-kuma --timeout=5m")),
            ("open", "kubectl -n uptime-kuma port-forward service/uptime-kuma 3001:3001"),
            ("cluster-cleanup", "kind delete cluster --name kadet-try"),
            ("cleanup", f"docker image rm {image}")])
        for path in ("src/kadet_try/__init__.py", "src/kadet_try/project"):  # the sources it links
            self.assertTrue(os.path.exists(os.path.join(demo, path)), path)
            self.assertRegex(page, rf'href="https://github\.com/{OWNER}/registry/(blob|tree)/{commit}/demo/{path}"')
        self.assertIn("It is not for you if", page)
        self.assertIn("but not their signatures", page)

    def test_try_checks_digests(self):  # CAT-85
        spec = importlib.util.spec_from_file_location("kadet_try", os.path.join(HERE, "..", "demo", "src", "kadet_try", "__init__.py"))
        demo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(demo)
        with unittest.mock.patch.object(demo.urllib.request, "urlopen", lambda *_, **__: io.BytesIO(b"layer")):
            self.assertEqual(demo.get("https://example.org", "sha256:" + hashlib.sha256(b"layer").hexdigest()), b"layer")
            with self.assertRaisesRegex(SystemExit, "does not have the digest"):
                demo.get("https://example.org", "sha256:" + "0" * 64)

    def test_try_yanked(self):  # CAT-85b: the recipe version the demo pins, or the generator that version pins
        version = re.search(r"uptime-kuma:([0-9.]+)@", read(HERE, "..", "demo", "src", "kadet_try", "__init__.py")).group(1)
        for recipe, generator in (("leaks a password", None), (None, "renders a broken Service")):
            index = {"serial": 5, "generators": {"kubernetes": {"1.7.0": record("d", yanked=generator)}},
                     "recipes": {"uptime-kuma": {"1.0.0": recipe_record("uptime-kuma", "8"), version: recipe_record("uptime-kuma", "8", version, yanked=recipe)}}}
            with tempfile.TemporaryDirectory() as tmp:
                out = build(index, tmp, recipe_layers(os.path.join(tmp, "artifacts"), {"uptime-kuma": UPTIME_KUMA_FILES}))
                page = read(out, "try", "index.html")
            self.assertIn(f"The demo pins uptime-kuma {version}, and that version or its generator has been withdrawn.", page)
            self.assertNotIn("<pre", page)
            self.assertNotIn("<h2", page)  # neither the times of a demo that does not run nor "Next" alone
            self.assertIn('use the <a href="../playground/">playground</a>', page)

    def test_try_linked(self):  # CAT-85d
        self.assertIn('href="./try/"', self.page().split('<form class="find"', 1)[0])
        for name in ("quickstart", "playground"):
            self.assertIn('href="../try/"', self.page(name), name)
        self.assertIn("(https://kadet-hub.org/try/)", read(HERE, "..", "README.md").split("\n## ", 1)[0])

    def test_digests_in_code_panels(self):  # CAT-64, CAT-64a
        self.assertGreater(digests_shown(self, self.out), 0)

    def test_seo(self):  # CAT-11d over the new page
        result = subprocess.run([sys.executable, "-I", SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual((result.returncode, result.stdout), (0, ""))


# CAT-45: fixture stack posts; stack-a is the newer. LISTED_INDEX lists the generator kubernetes, not demo.
STACK_POSTS = {
    "stack-a": 'title: "Stack A: cert-manager and Valkey on Kubernetes"\ndate: 2000-01-02\n'
               'description: "The newer fixture stack: two recipes, a listed generator and one the fixture index does not list, each named in its front matter."\n'
               "stack:\n  recipes: [cert-manager, valkey]\n  generators: [kubernetes, demo]\n  example: stack-a",
    "stack-b": 'title: "Stack B: Valkey alone on Kubernetes with Kapitan"\ndate: 2000-01-01\n'
               'description: "The older fixture stack: one recipe and no generators, with its folder in kadet-hub/examples, named in its front matter."\n'
               "stack:\n  recipes: [valkey]\n  example: stack-b",
}


def stack_posts():
    """CAT-45: the committed blog posts with a stack field, by name."""
    blog = os.path.join(HERE, "site", "content", "blog")
    names = []
    for f in sorted(os.listdir(blog)):
        with open(os.path.join(blog, f), encoding="utf-8") as fh:
            if "\nstack:\n" in fh.read().split("\n---\n", 1)[0]:
                names.append(f[:-3])
    return names


def stack_build(tmp, posts, *args):
    """CAT-45: Hugo over the site with LISTED_INDEX and the generator old; posts maps a post's name to its front matter, or None to remove it."""
    site = os.path.join(tmp, "site")
    shutil.copytree(os.path.join(HERE, "site"), site)
    for name, front in posts.items():
        path = os.path.join(site, "content", "blog", name + ".md")
        if front is None:
            os.remove(path)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"---\n{front}\n---\n\nThe post.\n")
    os.makedirs(os.path.join(site, "data"))
    shutil.copy(os.path.join(HERE, "..", "policy", "tags.yaml"), os.path.join(site, "data", "tags.yaml"))
    recipe_classes(os.path.join(site, "assets", "classes"))
    index = dict(LISTED_INDEX, generators=dict(LISTED_INDEX["generators"], old=INDEX["generators"]["old"]))
    with open(os.path.join(site, "data", "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(view(index, OWNER, lambda _: None), f)
    shutil.copy(os.path.join(site, "data", "catalog.json"), os.path.join(site, "static", "catalog.json"))  # as catalog/build does
    out = os.path.join(tmp, "out")
    return out, subprocess.run(["hugo", "--logLevel", "error", "--source", site, "--destination", out, *args], capture_output=True, text=True, check=False)


class Stacks(unittest.TestCase):  # CAT-45 to CAT-50
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out, built = stack_build(cls.tmp.name, {**dict.fromkeys(stack_posts()), **STACK_POSTS})  # the fixtures alone
        if built.returncode:
            raise AssertionError(built.stderr)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts):
        with open(os.path.join(self.out, *parts, "index.html"), encoding="utf-8") as f:
            return f.read()

    def test_stacks_page(self):  # CAT-45, CAT-46
        page = self.page("stacks")
        self.assertEqual(re.findall(r'<li><a href="\.\./blog/([^/]+)/">', page), ["stack-a", "stack-b"])  # newest first
        self.assertIn('<li><a href="../blog/stack-a/">Stack A: cert-manager and Valkey on Kubernetes</a>'
                      "<p>The newer fixture stack: two recipes, a listed generator and one the fixture index does not list, each named in its front matter.</p>\n"
                      '<p>Recipes: <a href="../recipes/cert-manager/"><code>cert-manager</code></a>, <a href="../recipes/valkey/"><code>valkey</code></a></p>\n'
                      '<p>Generators: <a href="../generators/kubernetes/"><code>kubernetes</code></a>, <code>demo</code></p>\n'  # demo: no page
                      f'<p>Project: <a href="https://github.com/{OWNER}/examples/tree/main/stack-a">kadet-hub/examples/stack-a</a></p></li>', page)
        self.assertNotIn("Generators:", page.split("blog/stack-b/", 1)[1])
        with tempfile.TemporaryDirectory() as tmp:  # no stack post published
            out, built = stack_build(tmp, dict.fromkeys(stack_posts()))
            self.assertEqual(built.returncode, 0, built.stderr)
            with open(os.path.join(out, "stacks", "index.html"), encoding="utf-8") as f:
                self.assertIn('<p class="empty">No stack post is published yet.</p>', f.read())

    def test_used_in_stacks(self):  # CAT-48
        a = '<li><a href="../../blog/stack-a/">Stack A: cert-manager and Valkey on Kubernetes</a></li>'
        b = '<li><a href="../../blog/stack-b/">Stack B: Valkey alone on Kubernetes with Kapitan</a></li>'
        self.assertRegex(self.page("recipes", "valkey"), rf'<h2>Used in stacks</h2>\n<ul>{re.escape(a + b)}</ul>\s*<h2 id="s-versions">Versions</h2>')
        self.assertIn(f"<h2>Used in stacks</h2>\n<ul>{a}</ul>", self.page("recipes", "cert-manager"))
        self.assertNotIn("Used in stacks", self.page("recipes", "mysql"))
        page = self.page("generators", "kubernetes")
        self.assertRegex(page, r'<li><a href="#stacks">Used in stacks</a></li>\s*<li><a href="#versions">Versions</a>')  # CAT-19
        self.assertRegex(page, rf'(?s)<div class="main-col stack">.*<section class="stacks" aria-labelledby="stacks">\n'
                               rf'<h2 id="stacks">Used in stacks</h2>\n<ul>{re.escape(a)}</ul>\n</section>\s*<section class="versions"')
        self.assertNotIn("Used in stacks", self.page("generators", "old"))

    def test_queued_stack_posts(self):  # CAT-49: every committed stack post, also before its date
        with tempfile.TemporaryDirectory() as tmp:
            out, built = stack_build(tmp, {}, "--buildFuture")
            self.assertEqual(built.returncode, 0, built.stderr)
            with open(os.path.join(out, "stacks", "index.html"), encoding="utf-8") as f:
                page = f.read()
        self.assertGreaterEqual(len(stack_posts()), 5)
        self.assertEqual(sorted(re.findall(r'<li><a href="\.\./blog/([^/]+)/">', page)), stack_posts())
        entries = {f[:-5] for f in os.listdir(os.path.join(HERE, "..", "generators"))}
        for line in re.findall(r"<p>Generators: (.*?)</p>", page):
            for name in re.findall(r"<code>([^<]+)</code>", line):
                self.assertIn(name, entries)
        projects = re.findall(rf'<li><a href="\.\./blog/([^/]+)/">.*?<p>Project: <a href="https://github\.com/{OWNER}/examples/tree/main/([^"]+)">', page, re.DOTALL)
        self.assertEqual(len(projects), len(stack_posts()))
        for name, example in projects:  # CAT-50: the post's own project link
            with open(os.path.join(HERE, "site", "content", "blog", name + ".md"), encoding="utf-8") as f:
                link = f"(https://github.com/kadet-hub/examples/tree/main/{example})"
                self.assertTrue(link in f.read().split("\n---\n", 1)[1], f"{name}.md does not link {link}")

    def test_unknown_recipe_fails_the_build(self):  # CAT-49
        front = STACK_POSTS["stack-b"]
        for case, post, error in (("recipe", front.replace("[valkey]", "[valkey, no-such-recipe]"),
                                   "blog/stack-b.md: stack names the recipe no-such-recipe, which has no page at /recipes/no-such-recipe/"),
                                  ("example", front.replace("\n  example: stack-b", ""), "blog/stack-b.md: stack names no example"),
                                  *((f"example {bad}", front.replace("example: stack-b", f"example: {bad}"),  # CAT-50
                                     f"blog/stack-b.md: stack names the example {bad}, which is not a folder name of lowercase letters, digits and hyphens")
                                    for bad in ("Stack-B", "stack-b/", "stack-b/sub", "stack--b"))):
            with self.subTest(case), tempfile.TemporaryDirectory() as tmp:
                _, built = stack_build(tmp, {"stack-b": post})
                self.assertNotEqual(built.returncode, 0)
                self.assertIn(error, built.stderr)

    def test_seo(self):  # CAT-11d over the new page and sections
        result = subprocess.run([sys.executable, "-I", SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        removed = "|".join(stack_posts())  # CAT-11q: the fixture replaces the committed stack posts, which other posts link
        once = r"CAT-11w: guides/[a-z0-9-]+/index\.html: linked from 1 other page, not two"  # CAT-11w: a removed post linked it
        css = (r"CAT-11z: (style|harbour)\.css: has a comment|CAT-11u: \S+: loads \d+ bytes of css, more than the budget of \d+"  # Hugo alone: no CAT-11z step
               r"|CAT-11u: style\.css: \d+ bytes with gzip, more than the budget of \d+")
        left = [line for line in result.stdout.splitlines()
                if not re.fullmatch(rf"CAT-11q: blog/[a-z0-9-]+/index\.html: link to \.\./\.\./blog/({removed})/(#[a-z0-9-]+)?: no such page or file|{once}|{css}",
                                    line)]
        self.assertEqual(left, [])
        self.assertIn("../../blog/kubernetes-cluster-add-ons/: no such page or file", result.stdout)


# CAT-39: the rescan's image report (SEC-19): graded, ungraded, unscanned, outdated and by-tag pages, and recipes at main.
IMAGE = "registry.example/{}:1.0@sha256:" + "f" * 64
MAIN_SHA = "2" * 40
SECURITY = {"scanned": "2026-10-29T04:31:07Z", "trivy": "0.76.1", "db": "2026-10-29T07:17:11Z",
            "pages": {"generators/demo": {"1.10.0": [IMAGE.format("a"), IMAGE.format("b")]},
                      "generators/clean": {"1.0.0": [IMAGE.format("clean")]},
                      "generators/nopin": {"1.0.0": []},
                      "generators/failing": {"1.0.0": [IMAGE.format("a"), IMAGE.format("missing")]},
                      "generators/stale": {"1.0.0": [IMAGE.format("a")]},
                      "generators/tagged": {"1.0.0": ["registry.example/kubelet:v1.37.1", "quay.io/strimzi/kafka:1.3.0-kafka"]},
                      "recipes/cert-manager": {"1.1.0": [IMAGE.format("unknown")], f"main@{MAIN_SHA}": [IMAGE.format("a")]},
                      "recipes/valkey": {f"main@{MAIN_SHA}": [IMAGE.format("b")]},
                      "recipes/miniflux": {f"main@{MAIN_SHA}": ["postgres:18.6@sha256:" + "f" * 64, "ghcr.io/miniflux/miniflux:2.3.4@sha256:" + "f" * 64,
                                                                IMAGE.format("clean")]},
                      "recipes/no-page": {f"main@{MAIN_SHA}": [IMAGE.format("b")]}},
            "images": {IMAGE.format("a"): {"digest": "sha256:" + "f" * 64, "vulnerabilities": [
                           {"id": "CVE-2026-3", "severity": "UNKNOWN", "package": "zlib", "installed": "1.3", "fixed": ""},
                           {"id": "CVE-2026-2", "severity": "LOW", "package": "zlib", "installed": "1.3", "fixed": "1.3.1"},
                           {"id": "CVE-2026-1", "severity": "HIGH", "package": "<script>alert(10)</script>", "installed": "1.0\u202e", "fixed": ""}]},
                       IMAGE.format("b"): {"digest": "sha256:" + "f" * 64, "vulnerabilities": [
                           {"id": "CVE-2026-1", "severity": "HIGH", "package": "openssl", "installed": "3.0.1", "fixed": "3.0.2"},
                           {"id": "GHSA-aaaa-bbbb-cccc", "severity": "MEDIUM", "package": "golang.org/x/net", "installed": "0.1.0", "fixed": "0.2.0"}]},
                       IMAGE.format("clean"): {"digest": "sha256:" + "f" * 64, "vulnerabilities": []},
                       "postgres:18.6@sha256:" + "f" * 64: {"digest": "sha256:" + "f" * 64, "vulnerabilities": []},
                       "ghcr.io/miniflux/miniflux:2.3.4@sha256:" + "f" * 64: {"digest": "sha256:" + "f" * 64, "vulnerabilities": []},
                       IMAGE.format("unknown"): {"digest": "sha256:" + "f" * 64,
                                                 "vulnerabilities": [{"id": "CVE-2026-4", "severity": "UNKNOWN", "package": "x", "installed": "1", "fixed": ""}]},
                       IMAGE.format("missing"): {"error": "MANIFEST_UNKNOWN: manifest\x1b[31m unknown", "missing": True},  # by digest: still a failure
                       "registry.example/kubelet:v1.37.1": {"digest": "sha256:" + "7" * 64,
                                                            "vulnerabilities": [{"id": "CVE-2026-5", "severity": "LOW", "package": "y", "installed": "1", "fixed": ""}]},
                       "quay.io/strimzi/kafka:1.3.0-kafka": {"error": "MANIFEST_UNKNOWN: manifest unknown", "missing": True}}}
SECURITY_INDEX = {"serial": 9, "generators": {"demo": {"1.10.0": record("b")}, "clean": {"1.0.0": record("c")}, "nopin": {"1.0.0": record("d")},
                                              "failing": {"1.0.0": record("e")}, "stale": {"2.0.0": record("f")}, "tagged": {"1.0.0": record("9")},
                                              "old": {"0.1.0": record("1", yanked="entry removed")}},
                  "recipes": {"cert-manager": LISTED_INDEX["recipes"]["cert-manager"]}}


class Security(unittest.TestCase):  # CAT-39 to CAT-39c
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        report = os.path.join(cls.tmp.name, "security.json")
        with open(report, "w", encoding="utf-8") as f:
            json.dump(SECURITY, f)
        artifacts = recipe_layers(os.path.join(cls.tmp.name, "artifacts"), {"cert-manager": CERT_MANAGER_LAYER})
        cls.out = build(SECURITY_INDEX, cls.tmp.name, artifacts, security=report)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def page(self, *parts, name="index.html"):
        with open(os.path.join(self.out, *parts, name), encoding="utf-8") as f:
            return f.read()

    def fact(self, *parts):
        page = self.page(*parts)
        if parts[0] == "recipes":
            return re.search(r"<li>Image security: (.*?)</li>", page).group(1)
        return re.search(r"<dt>Image security</dt><dd>(.*?)</dd>", page).group(1)

    def test_report_on_the_pages(self):  # CAT-39: counts per severity, grade, scan time, link
        self.assertRegex(self.fact("generators", "demo"), r'^Grade <span class="grade grade-d">D</span> 5 findings, one per advisory and package, '
                         r"in the 2 images of version 1\.10\.0: CRITICAL 0, HIGH 2, MEDIUM 1, LOW 1, UNKNOWN 1\. Scanned 2026-10-29 04:31 UTC\. "
                         r'<a href="[./]*security/generators/demo/">Full report</a>$')
        self.assertRegex(self.fact("generators", "clean"), r'^Grade <span class="grade grade-a">A</span> 0 findings, .* in the 1 image of version 1\.0\.0: ')
        self.assertRegex(self.fact("recipes", "cert-manager"), r'^grade <span class="grade grade-u">-</span> 1 finding, .*UNKNOWN 1\. ')  # not main's
        self.assertIn("- Image security: grade -, 1 finding, one per advisory and package, in the 1 image of version 1.1.0: CRITICAL 0, HIGH 0, "
                      "MEDIUM 0, LOW 0, UNKNOWN 1. Scanned 2026-10-29 04:31 UTC. Full report: https://kadet-hub.org/security/recipes/cert-manager/\n",
                      self.page("recipes", "cert-manager", name="index.md"))  # CAT-37b

    def test_upstream_images(self):  # CAT-39: the grade rates the images, each linked to its registry page where it has one
        self.assertTrue(self.fact("recipes", "miniflux").endswith(
            '<br>The grade rates the upstream images the recipe pins, not the recipe: <a href="https://hub.docker.com/_/postgres"><code>postgres</code></a>, '
            '<a href="https://ghcr.io/miniflux/miniflux"><code>ghcr.io/miniflux/miniflux</code></a>, <code>registry.example/clean</code>.'))
        self.assertIn("\n- The grade rates the upstream images the recipe pins, not the recipe: postgres (https://hub.docker.com/_/postgres), "
                      "ghcr.io/miniflux/miniflux (https://ghcr.io/miniflux/miniflux), registry.example/clean\n",
                      self.page("recipes", "miniflux", name="index.md"))  # CAT-37b
        self.assertNotIn("upstream images", self.fact("recipes", "mysql"))  # not scanned: no grade, no note
        self.assertNotIn("upstream images", self.page("generators", "demo"))

    def test_by_tag(self):  # CAT-39a: a reference by tag is scanned at its digest then; a tag no registry serves names no image
        self.assertRegex(self.fact("generators", "tagged"), r'^Grade <span class="grade grade-b">B</span> 1 finding, one per advisory and package, '
                         r"in the 1 image of version 1\.0\.0, 1 by tag, digest at scan time: CRITICAL 0, HIGH 0, MEDIUM 0, LOW 1, UNKNOWN 0\. ")
        page = self.page("security", "generators", "tagged")
        self.assertIn(f"<p>By tag, digest at scan time: <code>sha256:{'7' * 64}</code></p>", page)
        self.assertIn(f'<p class="warning">{WARNING}No image at this tag on 2026-10-29: MANIFEST_UNKNOWN: manifest unknown</p>', page)

    def test_recipe_at_main(self):  # CAT-39: a recipe page without a listed version reports main of kadet-hub/recipes
        self.assertRegex(self.fact("recipes", "valkey"), r'^grade <span class="grade grade-d">D</span> 2 findings, one per advisory and package, '
                         rf"in the 1 image of main at {MAIN_SHA[:12]}: CRITICAL 0, HIGH 1, MEDIUM 1, LOW 0, UNKNOWN 0\. Scanned 2026-10-29 04:31 UTC\. "
                         r'<a href="[./]*security/recipes/valkey/">Full report</a>'
                         r"<br>The grade rates the upstream images the recipe pins, not the recipe: <code>registry\.example/b</code>\.$")
        self.assertIn(f"commit <code>{MAIN_SHA}</code>", self.page("security", "recipes", "valkey"))
        self.assertEqual(self.fact("recipes", "mysql"), "Not scanned: the image scan of 2026-10-29 did not cover main of kadet-hub/recipes.")
        self.assertFalse(os.path.exists(os.path.join(self.out, "security", "recipes", "no-page")))  # no recipe page to link it

    def test_not_scanned(self):  # CAT-39: the page says why instead of showing a grade
        self.assertEqual(self.fact("generators", "nopin"), "Version 1.0.0 names no image.")
        self.assertRegex(self.fact("generators", "failing"), r"^Not graded: 1 of the 2 images of version 1\.0\.0 could not be scanned on "
                         r'2026-10-29 04:31 UTC\. <a href="[./]*security/generators/failing/">Full report</a>$')
        self.assertEqual(self.fact("generators", "stale"), "Not scanned: the image scan of 2026-10-29 did not cover version 2.0.0.")
        self.assertEqual(self.fact("generators", "old"), "Not scanned: no version is listed.")
        for name in ("nopin", "stale", "old"):
            self.assertFalse(os.path.exists(os.path.join(self.out, "security", "generators", name)))

    def test_full_report(self):  # CAT-39b
        page = self.page("security", "generators", "demo")
        self.assertIn("<h1>Image security report: demo generator</h1>", page)
        self.assertIn('<meta name="description" content="Vulnerabilities that Trivy finds in the container images the generator demo names at 1.10.0, '
                      'with fixed versions, scanned daily by kadet-hub.">', page)
        self.assertIn(f"<h2><code>{IMAGE.format('a')}</code></h2>\n\n\n<p>CRITICAL 0, HIGH 1, MEDIUM 0, LOW 1, UNKNOWN 1</p>", page)
        rows = re.findall(r"<tr><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td><td>(.*?)</td></tr>", page)
        self.assertEqual(rows, [("CVE-2026-1", "HIGH", "&lt;script&gt;alert(10)&lt;/script&gt;", "1.0", ""),
                                ("CVE-2026-2", "LOW", "zlib", "1.3", "1.3.1"), ("CVE-2026-3", "UNKNOWN", "zlib", "1.3", ""),
                                ("CVE-2026-1", "HIGH", "openssl", "3.0.1", "3.0.2"), ("GHSA-aaaa-bbbb-cccc", "MEDIUM", "golang.org/x/net", "0.1.0", "0.2.0")])
        self.assertIn("Trivy 0.76.1 scanned the images with the vulnerability database of 2026-10-29.", page)
        self.assertNotIn("By tag", page)
        self.assertIn(f'<p class="warning">{WARNING}Not scanned: MANIFEST_UNKNOWN: manifest[31m unknown</p>', self.page("security", "generators", "failing"))
        self.assertIn("<p>No vulnerabilities found.</p>", self.page("security", "generators", "clean"))
        self.assertIn("<h1>Image security report: cert-manager recipe</h1>", self.page("security", "recipes", "cert-manager"))

    def test_overview(self):  # CAT-39d: /security/ links every report with its grade, and every footer links /security/
        reports = sorted(f"{kind}/{name}" for kind in ("generators", "recipes") for name in os.listdir(os.path.join(self.out, "security", kind)))
        overview = self.page("security")
        links = re.findall(r'<li><a href="\.\./security/([a-z]+/[a-z0-9-]+)/">([a-z0-9-]+)</a>(?:: grade <span class="grade grade-[a-fu]">[A-F-]</span>)?</li>',
                           overview)
        self.assertEqual(sorted(path for path, _ in links), reports)
        self.assertGreater(len(reports), 2)
        self.assertIn('<li><a href="../security/generators/demo/">demo</a>: grade <span class="grade grade-d">D</span></li>', overview)
        self.assertIn("<h1>Image security reports of generators and recipes</h1>", overview)
        for parts in ((), ("generators", "demo"), ("security", "recipes", "cert-manager")):
            self.assertRegex(re.search(r'<footer class="site">(.*?)</footer>', self.page(*parts), re.DOTALL).group(1),
                             r'<a href="[./]*security/">Image security</a>')

    def test_warnings_open_with_the_icon(self):  # CAT-59c
        self.assertGreater(warnings_open_with_the_icon(self, self.out), 1)

    def test_seo(self):  # CAT-11d over the new pages
        p = subprocess.run([sys.executable, SEO_CHECK, self.out, "--fixture"], capture_output=True, text=True, check=False)
        self.assertEqual(p.returncode, 0, p.stdout)

    def test_build_reads_the_newest_report(self):  # CAT-39c: the online build with gh, curl, git and oras faked
        shims = {"gh": 'echo "gh $*" >>"$LOG"\n'
                       'case "$1 $2" in\n'
                       '  "run list") printf "30\\n20\\n10\\n";;\n'
                       '  "run download") [[ $3 == 20 ]] || exit 1\n'
                       '    while (($#)); do case $1 in -D) mkdir -p "$2"; cp "$REPORT" "$2/security.json"; shift;; esac; shift; done;;\n'
                       '  *) exit 1;;\n'
                       'esac\n',
                 "curl": 'while (($#)); do case $1 in -o) out=$2; shift;; https://*) url=$1;; esac; shift; done\n'
                         'case $url in\n'
                         '  https://raw.githubusercontent.com/*/recipes/*/*) cp "$RECIPES/inventory/classes/recipes/${url#https://raw.githubusercontent.com/*/recipes/*/}" "$out";;\n'
                         '  *) exit 22;;\n'
                         'esac\n',
                 "git": 'printf "%s\\trefs/heads/main\\n" "$RECIPES_SHA"\n',
                 "oras": "exit 1\n"}
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "bin"))
            for name, script in shims.items():
                with open(os.path.join(tmp, "bin", name), "w", encoding="utf-8") as f:
                    f.write("#!/usr/bin/env bash\n" + script)
                os.chmod(os.path.join(tmp, "bin", name), 0o755)
            recipes, log, report = os.path.join(tmp, "recipes"), os.path.join(tmp, "gh.log"), os.path.join(tmp, "report.json")
            recipe_classes(os.path.join(recipes, "inventory", "classes"))
            with open(report, "w", encoding="utf-8") as f:
                json.dump(SECURITY, f)
            with open(os.path.join(tmp, "index.json"), "w", encoding="utf-8") as f:
                json.dump({"serial": 1, "generators": {"demo": {"1.10.0": record("b")}}}, f)
            env = dict(os.environ, OWNER=OWNER, PATH=os.path.join(tmp, "bin") + os.pathsep + os.environ["PATH"], LOG=log, RECIPES=recipes,
                       RECIPES_SHA=CHART_RECIPE_SHA, REPORT=report)
            env.pop("CATALOG_OFFLINE", None)
            subprocess.run([os.path.join(HERE, "build"), os.path.join(tmp, "index.json"), os.path.join(tmp, "out")], env=env, check=True, capture_output=True)
            with open(log, encoding="utf-8") as f:
                calls = [c for c in f.read().splitlines() if c.startswith("gh run ")]
            with open(os.path.join(tmp, "out", "security", "generators", "demo", "index.html"), encoding="utf-8") as f:
                self.assertIn("GHSA-aaaa-bbbb-cccc", f.read())
        self.assertEqual(calls[0], f"gh run list -R {OWNER}/registry --workflow scheduled.yml --branch main --limit 7 --json databaseId --jq .[].databaseId")
        self.assertEqual([c.split()[3] for c in calls[1:]], ["30", "20"])  # 30 has no report; 10 is not read
        self.assertIn("-n security-report", calls[2])


class View(unittest.TestCase):
    def test_security_grade(self):  # CAT-39: Artifact Hub's letters
        zero = dict.fromkeys(("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN"), 0)
        for counts, letter in ((zero, "A"), (dict(zero, UNKNOWN=3), "-"), (dict(zero, LOW=1, UNKNOWN=3), "B"), (dict(zero, MEDIUM=1, LOW=9), "C"),
                               (dict(zero, HIGH=1, MEDIUM=1), "D"), (dict(zero, CRITICAL=1, HIGH=9), "F")):
            self.assertEqual(grade(counts), letter, counts)

    def test_security_of_the_shown_version(self):  # CAT-39: another version or a malformed entry is no result
        report = {"scanned": "2026-10-29T04:31:07Z", "images": {"r": ["not", "a", "dict"]},
                  "pages": {"generators/a": {"1.0.0": ["r"]}, "generators/b": {"0.9.0": []}, "generators/c": ["x"],
                            "recipes/d": {"main@" + "1" * 40: []}, "recipes/e": {"main@x": []}}}
        found = security(report, [{"name": n, "latest": {"version": "1.0.0"}} for n in "abc"], [{"name": "d", "latest": {"version": "1.0.0"}}])
        self.assertEqual(found["generators"], {"a": {"version": "1.0.0", "failed": 1, "counts": None, "total": None, "grade": None, "count": 1, "tagged": 1,
                                                     "images": [{"ref": "r", "tag": True, "digest": "", "error": "no result", "missing": False,
                                                                 "counts": None, "findings": []}]}})
        self.assertEqual((found["recipes"], found["main"]), ({}, {}))  # d is listed, e names no commit

    def test_image_registry_pages(self):  # CAT-39: Docker Hub, ghcr.io and Quay; other registries and odd names get no link
        digest = "@sha256:" + "a" * 64
        for ref, expected in (
                ("docker.io/louislam/uptime-kuma:2.5.9" + digest, ("docker.io/louislam/uptime-kuma", "https://hub.docker.com/r/louislam/uptime-kuma")),
                ("miniflux/miniflux:2.3.4" + digest, ("miniflux/miniflux", "https://hub.docker.com/r/miniflux/miniflux")),
                ("postgres:18.6" + digest, ("postgres", "https://hub.docker.com/_/postgres")),
                ("docker.io/library/rabbitmq:4.3.6-management", ("docker.io/library/rabbitmq", "https://hub.docker.com/_/rabbitmq")),
                ("ghcr.io/immich-app/immich-server:v3.3.5" + digest, ("ghcr.io/immich-app/immich-server", "https://ghcr.io/immich-app/immich-server")),
                ("quay.io/strimzi/kafka:1.3.0-kafka", ("quay.io/strimzi/kafka", "https://quay.io/repository/strimzi/kafka")),
                ("registry.k8s.io/kube-apiserver:v1.37.1", ("registry.k8s.io/kube-apiserver", None)),
                ("localhost:5000/app:1", ("localhost:5000/app", None)),
                ('ghcr.io/x/"><script>:1', ('ghcr.io/x/"><script>', None))):
            self.assertEqual(registry_page(ref), expected, ref)

    def test_readme_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            small, big, none = (os.path.join(tmp, n) for n in ("small.tar", "big.tar", "none.tar"))
            artifact(small, {"./README.md": "# hi\n"})
            artifact(big, {"README.md": "x" * (README_MAX + 1)})
            artifact(none, {"docs/README.md": "# nested\n"})
            self.assertEqual(readme(small), "# hi\n")
            self.assertIsNone(readme(big))
            self.assertIsNone(readme(none))
            self.assertIsNone(readme(os.path.join(tmp, "missing.tar")))

    def test_schema_kinds_from_sbom_file_names(self):  # CAT-29
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "s.spdx.json")
            sbom(path, SBOM_FILES)
            self.assertEqual(schema_kinds(path), [("core", "configmap", "v1"), ("gateway.networking.k8s.io", "httproute", "v1"),
                                                  ("gateway.networking.k8s.io", "httproute", "v1beta1")])
            for text in ("not json", "[]", '{"files": [1, {"fileName": 2}]}'):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                self.assertEqual(schema_kinds(path), [], text)
            self.assertEqual(schema_kinds(os.path.join(tmp, "missing.json")), [])

    def test_schema_sources_in_the_qa7_form(self):  # CAT-29c
        text = ("# QA-7\nkubevirt.io:\n  software: KubeVirt (CDI) / x\n  copyright:\n    - x\n    software: nested\n"
                "core/v1alpha1:\n  software: Talos\r\n  version: 1.14.3\nnone.io:\n  version: 1\n")
        self.assertEqual(schema_sources(text), {"kubevirt.io": "KubeVirt (CDI) / x", "core/v1alpha1": "Talos", "none.io": None})
        for bad in ('"quoted.io":\n  software: X\n', "flow.io: {software: X}\n", "a.io:\n  software: 'X'\n", "a.io:\n  software: X # note\n",
                    "a.io:\n  software: X\u202e\n", "---\na.io:\n  software: X\n"):
            self.assertEqual(schema_sources(text + bad), {}, bad)  # nothing named rather than a name for the wrong group
        self.assertEqual(schema_sources(None), {})

    def test_kinds_from_the_record_or_the_sbom(self):  # CAT-29, CAT-26
        index = {"generators": dict(INDEX["generators"], alpha={"1.0.0": record("e")}, zulu={"1.0.0": record("f")})}
        with tempfile.TemporaryDirectory() as tmp:
            sbom(os.path.join(tmp, "demo", "1.10.0.spdx.json"), ["./schemas/apps/deployment_v1.json"])  # the record wins
            sbom(os.path.join(tmp, "demo", "1.2.0.spdx.json"), ["./schemas/apps/statefulset_v1.json"])  # not the latest
            sbom(os.path.join(tmp, "old", "0.1.0.spdx.json"), ["./schemas/apps/daemonset_v1.json"])  # every version yanked
            sbom(os.path.join(tmp, "alpha", "1.0.0.spdx.json"), ["./schemas/core/configmap_v1.json"])
            sbom(os.path.join(tmp, "zulu", "1.0.0.spdx.json"), ["./schemas/core/configmap_v1.json"])
            result = view(index, OWNER, lambda _: None, sboms=tmp)
        gens = {g["name"]: g for g in result["generators"]}
        self.assertEqual([gens[n]["kinds"] for n in ("demo", "alpha", "old")], [["ConfigMap", "HTTPRoute"], ["configmap"], []])
        self.assertEqual(result["kinds"], {
            "core": {"configmap": {"name": "ConfigMap", "page": False, "rendered": ["demo"], "schema": ["alpha", "zulu"],
                                   "versions": {"v1": ["demo"]}}},
            "gateway.networking.k8s.io": {"httproute": {"name": "HTTPRoute", "page": False, "rendered": ["demo"], "schema": [],
                                                        "versions": {"gateway.networking.k8s.io/v1": ["demo"]}}}})
        self.assertEqual(view({"generators": {"x": {"1.0.0": record("a")}}}, OWNER, lambda _: None)["kinds"], {})  # no record, no SBOM

    def test_display_data_from_the_api(self):
        answers = {"/repos/example/demo": {"stargazers_count": 0}, "/user/331675722": {"login": "someone"}}
        g = view(INDEX, OWNER, answers.get)["generators"][0]
        self.assertEqual((g["stars"], g["owners"]), ("0", [{"id": "331675722", "login": "someone"}]))
        self.assertEqual(g["latest"]["version"], "1.10.0")
        self.assertIsNone(g["stars_shared"])

    def test_shared_stars_are_labelled(self):
        index = {"generators": dict(INDEX["generators"], two={"1.0.0": record("e")})}
        gens = {g["name"]: g for g in view(index, OWNER, {"/repos/example/demo": {"stargazers_count": 9}}.get)["generators"]}
        self.assertEqual((gens["demo"]["stars_shared"], gens["two"]["stars_shared"]), (2, 2))
        self.assertEqual(gens["old"]["stars_shared"], 2)  # all yanked: not counted, but its repo's stars are shared
        g = view(index, OWNER, lambda _: None)["generators"][0]
        self.assertIsNone(g["stars_shared"])  # no stars, no label


class ReleaseDigest(unittest.TestCase):  # CAT-36b
    INDEX: ClassVar[dict] = {"serial": 9, "generators": {
        "demo": {"1.0.0": dict(record("a"), published="2026-10-09T05:00:00Z"),  # the import week: no post
                 "1.1.0": dict(record("b"), published="2026-10-13T08:00:00Z"),
                 "1.2.0": dict(record("c"), published="2026-10-18T23:59:59Z"),
                 "1.3.0": dict(record("d", yanked="broken"), published="2026-10-14T08:00:00Z")},
        "plain": {"0.1.0": dict(record("e"), published="2026-10-26T00:00:00Z"),  # first version: new
                  "0.2.0": dict(record("f"), published="2099-01-05T00:00:00Z")}}}

    def test_weeks(self):
        weeks = releases(self.INDEX)
        self.assertEqual([(w["monday"], w["date"]) for w in weeks],
                         [("2026-10-12", "2026-10-19"), ("2026-10-26", "2026-11-02"), ("2099-01-05", "2099-01-12")])
        demo = weeks[0]["generators"]
        self.assertEqual([(g["name"], g["versions"], g["new"]) for g in demo], [("demo", ["1.1.0", "1.2.0"], False)])
        self.assertTrue(demo[0]["changelog"].endswith("/CHANGELOG.md"))
        self.assertEqual([(g["name"], g["new"]) for g in weeks[1]["generators"]], [("plain", True)])

    def test_posts(self):
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, {"HUGO_BUILDFUTURE": "true"}):
            out = build(self.INDEX, tmp)
            with open(os.path.join(out, "blog", "releases-2026-10-12", "index.md"), encoding="utf-8") as f:
                md = f.read()
            with open(os.path.join(out, "blog", "releases-2026-10-26", "index.html"), encoding="utf-8") as f:
                html = f.read()
        self.assertTrue(md.startswith("# Kapitan generator releases, 12 to 18 October 2026\n"), md)
        self.assertIn("\n| [demo](/generators/demo/) | 1.1.0, 1.2.0 | [CHANGELOG](", md)
        self.assertNotIn("1.3.0", md)
        self.assertIn("<title>Kapitan generator releases, 26 October to 1 November 2026", html)
        self.assertIn('<time datetime="2026-11-02">', html)
        self.assertIn("plain</a> (new)", html)
        self.assertRegex(html, r'<meta property="og:image" content="https://kadet-hub\.org/og/[\w-]+\.png">')  # CAT-58: no tools, the title alone
        self.assertIn('<meta property="og:image:alt" content="kadet-hub.org: Kapitan generator releases, 26 October to 1 November 2026">', html)
        with tempfile.TemporaryDirectory() as tmp:
            out = build(self.INDEX, tmp)
            self.assertFalse(os.path.exists(os.path.join(out, "blog", "releases-2099-01-05")))  # future-dated: left out
            self.assertFalse(os.path.exists(os.path.join(out, "blog", "releases-2026-10-05")))
        self.assertNotIn("## demo", md)  # no artifact layer: the line only
        self.assertNotIn("Full changelog", md)

    # The CHANGELOG.md of demo's latest listed version, 1.2.0: sections of other versions, markup and control characters.
    CHANGELOG = ("# Changelog\n\n## [1.3.0] - 2026-10-14\n\n- yanked entry\n\n## 1.2.0-rc.1\n\n- rc entry\n\n## 11.2.0\n\n- other entry\n\n"
                 "## [1.2.0] - 2026-10-18\n\n### Fixed\n\n- fix <script>alert(8)</script>\x1b\u202e one, see [docs](docs/x.md),"
                 " [site](https://example.org/y) and [above](#fixed)\n- ## nested\n\nUnderlined\n---\n\n{{< nope >}}\n\n"
                 "## v1.1.0\n\n```yaml\n## not a heading\n```\n" + "".join(f"- change {i}\n" for i in range(20))
                 + "\n## [1.0.0] - 2026-10-09\n\n- import entry\n")

    def test_sections(self):
        from view import changelog_sections as sections
        found = sections(self.CHANGELOG, ["1.3.0", "1.2.0", "1.1.0", "1.0.0"])
        self.assertTrue(found["1.2.0"].startswith("#### Fixed\n\n- fix <script>alert(8)</script> one,"), found["1.2.0"])
        self.assertNotIn("rc entry", found["1.2.0"])
        self.assertNotIn("other entry", found["1.2.0"])
        self.assertIn("\n## not a heading\n", found["1.1.0"])  # inside a fence: kept, no heading
        self.assertEqual(found["1.0.0"], "- import entry")
        with tempfile.TemporaryDirectory() as tmp:  # no CHANGELOG.md in the layer
            artifact(os.path.join(tmp, "a.tar"), {"./README.md": "# Plain\n"})
            self.assertEqual(sections(readme(os.path.join(tmp, "a.tar"), "CHANGELOG.md"), ["1.0.0"]), {})
        g = releases(self.INDEX, {"demo": sections("## 1.0.0\n\n- other version", ["1.0.0"])})[0]["generators"][0]
        self.assertEqual((g["entries"], g["cut"]), ([], False))  # no section for the week's versions: the line only

    def test_excerpt_is_capped(self):
        from view import changelog_sections as sections
        found = sections(self.CHANGELOG, ["1.2.0", "1.1.0"])
        g = releases(self.INDEX, {"demo": found})[0]["generators"][0]
        self.assertEqual([e["version"] for e in g["entries"]], ["1.2.0", "1.1.0"])  # newest first
        self.assertTrue(g["cut"])
        self.assertEqual(sum(e["text"].count("\n") + 1 for e in g["entries"]), 15)
        g = releases(self.INDEX, {"demo": {"1.1.0": "- one\n```\ncode"}})[0]["generators"][0]
        self.assertEqual((g["entries"], g["cut"]), ([{"version": "1.1.0", "text": "- one\n```\ncode\n```"}], False))

    def test_changelog_in_posts(self):
        with tempfile.TemporaryDirectory() as tmp, unittest.mock.patch.dict(os.environ, {"HUGO_BUILDFUTURE": "true"}):
            os.makedirs(os.path.join(tmp, "artifacts"))
            artifact(os.path.join(tmp, "artifacts", "demo.tar"), {"./README.md": "# Demo\n", "./CHANGELOG.md": self.CHANGELOG})
            with open(os.path.join(tmp, "artifacts", "plain.tar"), "w", encoding="utf-8") as f:
                f.write("not a tar")  # unreadable layer
            out = build(self.INDEX, tmp, artifacts=os.path.join(tmp, "artifacts"))
            post = os.path.join(out, "blog", "releases-2026-10-12")
            with open(os.path.join(post, "index.md"), encoding="utf-8") as f:
                md = f.read()
            with open(os.path.join(post, "index.html"), encoding="utf-8") as f:
                html = f.read()
            with open(os.path.join(out, "blog", "releases-2026-10-26", "index.md"), encoding="utf-8") as f:
                plain = f.read()
            seo = subprocess.run([sys.executable, "-I", SEO_CHECK, out, "--fixture"], capture_output=True, text=True, check=False)
        # CAT-11b: headings do not skip a level. CAT-83b reports the fixture's versions of 2099, which only HUGO_BUILDFUTURE shows.
        self.assertEqual([line for line in seo.stdout.splitlines() if not line.startswith("CAT-83b")], [])
        self.assertIn("| [demo](/generators/demo/) | 1.1.0, 1.2.0 | [CHANGELOG](", md)  # the line stays
        self.assertIn("\n## demo\n\n### demo 1.2.0\n\n#### Fixed\n\n- fix <script>alert(8)</script> one,", md)
        self.assertIn("\n### demo 1.1.0\n\n```yaml\n## not a heading\n```\n- change 0\n", md)
        self.assertIn(f"\n[Full changelog](https://github.com/example/demo/blob/{'c' * 40}/CHANGELOG.md)\n", md)
        for text in ("yanked entry", "rc entry", "other entry", "import entry", "change 19", "\x1b", "\u202e"):
            self.assertNotIn(text, md)
            self.assertNotIn(text, html)
        self.assertNotIn("<script>alert", html)
        self.assertIn('<a href="https://example.org/y" rel="nofollow ugc noopener">site</a>', html)
        self.assertIn(f'<a href="https://github.com/example/demo/blob/{"c" * 40}/docs/x.md" rel="nofollow ugc noopener">docs</a>', html)
        self.assertIn(f'href="https://github.com/example/demo/blob/{"c" * 40}/CHANGELOG.md#fixed" rel="nofollow ugc noopener">above</a>', html)
        self.assertIn("{{&lt; nope &gt;}}", html)  # no shortcode call
        levels = [int(n) for n in re.findall(r"<h([1-6])", html[html.index('id="changes-demo"') - 8:html.index('class="post-foot"')])]
        self.assertEqual(levels[:2], [2, 3])
        self.assertTrue(all(n >= 4 for n in levels[2:] if n != 3), levels)
        self.assertIn('id="changes-demo-1.2.0-fixed"', html)
        self.assertIn(">Full changelog</a>", html)
        self.assertNotIn("## plain", plain)  # unreadable layer: the line only
        self.assertIn("| [plain](/generators/plain/) (new) | 0.1.0 | [CHANGELOG](", plain)


class Discussions(unittest.TestCase):
    """catalog/discussions against a fake gh (CAT-20)."""

    def run_with(self, categories, nodes):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        log = self.log = os.path.join(tmp.name, "log")
        state = os.path.join(tmp.name, "nodes.json")
        with open(state, "w", encoding="utf-8") as f:
            json.dump(nodes, f)
        gh = os.path.join(tmp.name, "gh")
        with open(gh, "w", encoding="utf-8") as f:
            f.write(f"""#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
query = next(a.split("=", 1)[1] for a in args if a.startswith("query="))
fields = dict(a.split("=", 1) for a in args if "=" in a and not a.startswith("query="))
nodes = json.load(open({state!r}))
if "createDiscussion" in query:
    open({log!r}, "a").write(fields["t"] + "\\n")
    open({log!r} + ".body", "w").write(fields["b"])
    nodes.append({{"title": fields["t"], "url": "https://github.com/kadet-hub/registry/discussions/" + str(len(nodes) + 1),
                  "author": {{"login": "github-actions"}}, "reactions": {{"totalCount": 0}}}})
    json.dump(nodes, open({state!r}, "w"))
    print("{{}}")
elif "discussionCategories" in query:
    print(json.dumps({{"id": "R_1", "discussionCategories": {{"nodes": {categories!r}}}}}))
else:
    print(json.dumps({{"pageInfo": {{"hasNextPage": False}}, "nodes": nodes}}))
""")
        os.chmod(gh, 0o755)
        index = os.path.join(tmp.name, "index.json")
        with open(index, "w", encoding="utf-8") as f:
            json.dump({"generators": dict(INDEX["generators"], keda={"1.0.0": record("e")}, squatted={"1.0.0": record("f")})}, f)
        env = dict(os.environ, OWNER=OWNER, PATH=tmp.name + os.pathsep + os.environ["PATH"])
        p = subprocess.run([os.path.join(HERE, "discussions"), index], env=env, capture_output=True, text=True, check=True)
        created = []
        if os.path.exists(log):
            with open(log, encoding="utf-8") as f:
                created = f.read().split()
        return json.loads(p.stdout), created, p.stderr

    def test_opens_missing_counts_only_its_own(self):
        url = "https://github.com/kadet-hub/registry/discussions/"
        nodes = [{"title": "keda", "url": url + "1", "author": {"login": "github-actions"}, "reactions": {"totalCount": 4}},
                 {"title": "squatted", "url": url + "2", "author": {"login": "someone"}, "reactions": {"totalCount": 99}}]
        result, created, _ = self.run_with([{"id": "C_1", "name": "Generators"}], nodes)
        self.assertEqual(created, ["demo"])  # not old (all yanked), not keda or squatted (title exists)
        with open(self.log + ".body", encoding="utf-8") as f:
            body = f.read()
        self.assertIn("👍 this post if you use **demo**", body)
        self.assertIn("(https://kadet-hub.org/generators/demo/)", body)
        self.assertIn(f"(https://github.com/{OWNER}/registry/issues/new?template=generator-report.yml&generator=demo)", body)
        self.assertEqual(result, {"keda": {"url": url + "1", "up": 4}, "demo": {"url": url + "3", "up": 0}})

    def test_without_the_category_nothing_is_opened(self):
        result, created, err = self.run_with([{"id": "C_0", "name": "General"}], [])
        self.assertEqual((result, created), ({}, []))
        self.assertIn('no "Generators" discussion category', err)



# CAT-83a: a page that CAT-11g names, before the pull request.
PAGE = "---\ntitle: A guide\ndescription: What it says.\nlastmod: 2026-01-01\nselected: false\n---\n\nText with a tpyo.\n"


class LastmodCheck(unittest.TestCase):  # CAT-83a
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = self.tmp.name
        self.git("init", "-q", "-b", "main")
        for path in ("guides/a.md", "guides/moved.md", "guides/gone.md", "generators.md"):
            self.put(path, PAGE)
        self.commit("2026-01-01")
        self.base = self.git("rev-parse", "HEAD").strip()
        self.git("checkout", "-q", "-b", "change")

    def git(self, *args, day="2026-01-01"):
        env = dict(os.environ, GIT_AUTHOR_DATE=f"{day}T12:00:00Z", GIT_COMMITTER_DATE=f"{day}T12:00:00Z", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.org", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@example.org")
        return subprocess.run(["git", *args], cwd=self.repo, env=env, check=True, capture_output=True, text=True).stdout

    def put(self, path, text):
        full = os.path.join(self.repo, "catalog", "site", "content", path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as f:
            f.write(text)

    def commit(self, day):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change", day=day)

    def findings(self):
        result = subprocess.run([sys.executable, "-I", os.path.join(HERE, "lastmod_check.py"), self.base], cwd=self.repo,
                                capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 1 if result.stdout else 0, result.stderr)
        return [line.split(": ", 2)[1].removeprefix("catalog/site/content/") for line in result.stdout.splitlines()]

    def test_added_dates(self):  # CAT-84
        self.put("blog/post.md", "---\ntitle: Post\ndate: 2026-02-10\n---\n\nQueued.\n")
        self.commit("2026-02-01")
        os.rename(os.path.join(self.repo, "catalog/site/content/guides/a.md"), os.path.join(self.repo, "catalog/site/content/recipes.md"))
        os.rename(os.path.join(self.repo, "catalog/site/content/blog/post.md"), os.path.join(self.repo, "catalog/site/content/guides/post.md"))
        self.put("guides/new.md", "---\ntitle: New\n---\n\nNew.\n")
        self.commit("2026-03-05")
        added = added_dates(self.repo)
        self.assertEqual({k: added.get(k) for k in ("recipes.md", "guides/post.md", "guides/moved.md", "guides/new.md")},
                         {"recipes.md": "2026-01-01", "guides/post.md": "2026-02-10", "guides/moved.md": "2026-01-01", "guides/new.md": "2026-03-05"})
        with tempfile.TemporaryDirectory() as tmp:
            self.git("clone", "-q", "--depth", "1", f"file://{self.repo}", tmp)
            self.assertEqual(added_dates(tmp), {})  # every file would have the date of the one commit

    def test_text_changes_need_a_new_date(self):
        for name, new in (("typo", PAGE.replace("tpyo", "typo")), ("title", PAGE.replace("A guide", "The guide")),
                          ("description", PAGE.replace("What it says.", "What it now says.")),
                          ("new front matter", PAGE.replace("lastmod:", "terms:\n- name: x\nlastmod:"))):
            with self.subTest(name):
                self.git("reset", "-q", "--hard", self.base)
                self.put("guides/a.md", new)
                self.commit("2026-03-05")
                self.assertEqual(self.findings(), ["guides/a.md"])
                self.put("guides/a.md", new.replace("lastmod: 2026-01-01", "lastmod: 2026-03-05"))
                self.commit("2026-03-05")
                self.assertEqual(self.findings(), [])

    def test_the_date_must_reach_the_newest_commit(self):
        self.put("guides/a.md", PAGE.replace("tpyo", "typo").replace("2026-01-01", "2026-03-04"))
        self.commit("2026-03-05")
        self.assertEqual(self.findings(), ["guides/a.md"])

    def test_changes_that_are_no_text(self):
        self.put("guides/a.md", PAGE.replace("selected: false", "selected: true\ntopics:\n- ci\ntools: [Helm]\naliases: [/x/]"))
        self.put("generators.md", PAGE.replace("tpyo", "typo"))  # no page the rules name
        os.rename(os.path.join(self.repo, "catalog/site/content/guides/moved.md"), os.path.join(self.repo, "catalog/site/content/guides/renamed.md"))
        os.remove(os.path.join(self.repo, "catalog/site/content/guides/gone.md"))
        self.commit("2026-03-05")
        self.assertEqual(self.findings(), [])

    def test_new_pages_renames_with_edits_and_queued_posts(self):
        self.put("recipes/new.md", PAGE.replace("lastmod: 2026-01-01\n", ""))
        self.put("blog/queued.md", "---\ntitle: Queued\ndate: 2026-04-01\n---\n\nLater.\n")
        self.put("blog/old.md", "---\ntitle: Old\ndate: 2026-02-01\n---\n\nBackdated.\n")
        os.remove(os.path.join(self.repo, "catalog/site/content/guides/moved.md"))
        self.put("guides/renamed.md", PAGE.replace("tpyo", "typo"))
        self.commit("2026-03-05")
        self.assertEqual(sorted(self.findings()), ["blog/old.md", "guides/renamed.md", "recipes/new.md"])

    def test_the_author_date_counts_after_a_rebase(self):
        self.put("guides/a.md", PAGE.replace("tpyo", "typo").replace("2026-01-01", "2026-03-05"))
        self.commit("2026-03-05")
        self.git("commit", "-q", "--amend", "--no-edit", day="2026-06-01")  # a new committer date, the same author date
        self.assertEqual(self.findings(), [])


def tags_file_day():
    """The sitemap form of the commit of policy/tags.yaml, "" in a shallow clone, as CI's checkout is."""
    with contextlib.redirect_stdout(io.StringIO()):
        return (git_dates(os.path.join(HERE, ".."))("policy/tags.yaml") or "").replace("Z", "+00:00")


class LastmodRules(unittest.TestCase):  # CAT-83, CAT-83b
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = site_fixture(cls.tmp.name)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def sitemap(self, out=None):
        with open(os.path.join(out or self.out, "sitemap.xml"), encoding="utf-8") as f:
            xml = f.read()
        return xml, {loc.removeprefix("https://kadet-hub.org/"): day for loc, day in
                     re.findall(r"<loc>(.*?)</loc>(?:\s*<lastmod>(.*?)</lastmod>)?", xml)}

    def test_view_dates(self):
        def at(d, day, **kw):
            return dict(record(d, **{k: v for k, v in kw.items() if k in ("yanked", "tags")}), published=f"2026-{day}T00:00:00Z",
                        kinds=kw.get("kinds", []))
        cm = [{"group": "", "version": "v1", "kind": "ConfigMap"}]
        index = {"generators": {"a": {"1.0.0": at("a", "01-01", tags=("helm", "ci"), kinds=cm), "1.1.0": at("b", "02-01", tags=("helm",))},
                                "b": {"1.0.0": at("c", "01-15", yanked="broken")},
                                "c": {"1.0.0": at("d", "01-10")}},
                 "recipes": {"r": {"1.0.0": dict(at("e", "01-20"), generators=[{"name": "b", "version": "1.0.0"}])},
                             "s": {"1.0.0": dict(at("f", "01-20"), generators=[{"name": "a", "version": "1.0.0"}])}}}
        asked = []

        def changed(path):
            asked.append(path)
            return {"generators/b.yaml": "2026-05-01T10:00:00Z", "policy/tags.yaml": "2026-01-02T00:00:00Z"}.get(path)
        v = view(index, OWNER, lambda _: None, changed=changed)
        self.assertEqual({g["name"]: g["lastmod"] for g in v["generators"]},
                         {"a": "2026-02-01T00:00:00Z", "b": "2026-05-01T10:00:00Z", "c": "2026-01-10T00:00:00Z"})
        # a recipe moves when a generator it pins is yanked
        self.assertEqual({r["name"]: r["lastmod"] for r in v["recipes"]}, {"r": "2026-05-01T10:00:00Z", "s": "2026-01-20T00:00:00Z"})
        self.assertEqual(v["dates"]["generators"], "2026-05-01T10:00:00Z")
        self.assertEqual(v["dates"]["tags"]["ci"], "2026-02-01T00:00:00Z")  # the version that dropped the tag moves its page
        self.assertEqual(v["dates"]["kinds"]["core"]["configmap"], "2026-02-01T00:00:00Z")  # and the one that dropped the kind
        self.assertEqual(v["dates"]["tags_file"], "2026-01-02T00:00:00Z")
        # the history dates only what is yanked or has an advisory
        self.assertEqual(sorted(set(asked)), ["generators/b.yaml", "policy/tags.yaml"])

    def test_git_dates_need_the_full_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = os.path.join(tmp, "repo")
            env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t",
                       GIT_AUTHOR_EMAIL="t@example.org", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.org")

            def git(*args, day="2026-01-01T00:00:00Z"):
                subprocess.run(["git", *args], env=dict(env, GIT_COMMITTER_DATE=day), check=True, capture_output=True)
            git("init", "-q", repo)
            for name, day in (("entry", "2026-02-03T23:30:00-02:00"), ("other", "2026-03-04T00:00:00Z")):
                with open(os.path.join(repo, name), "w", encoding="utf-8") as f:
                    f.write(name)
                git("-C", repo, "add", name)
                git("-C", repo, "commit", "-q", "-m", name, day=day)
            os.remove(os.path.join(repo, "other"))
            git("-C", repo, "commit", "-q", "-a", "-m", "gone", day="2026-04-05T00:00:00Z")
            shallow = os.path.join(tmp, "shallow")
            git("clone", "-q", "--depth", "1", f"file://{repo}", shallow)
            full = git_dates(repo)
            self.assertEqual((full("entry"), full("other"), full("never")), ("2026-02-04T01:30:00Z", "2026-04-05T00:00:00Z", None))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertIsNone(git_dates(shallow)("entry"))
            self.assertIn("::warning::no full git history", out.getvalue())

    def test_content_pages_carry_their_dates(self):
        _, found = self.sitemap()
        for name in ("about", "glossary", "imprint", "privacy", "quickstart", "try"):
            day = re.search(r"^lastmod: (\d{4}-\d{2}-\d{2})$", read(SITE, "content", name + ".md"), re.MULTILINE)
            self.assertEqual(found[f"{name}/"], f"{day.group(1)}T00:00:00+00:00", name)

    def test_sitemap_dates(self):
        xml, found = self.sitemap()
        self.assertNotIn("changefreq", xml)
        # demo's versions were published 2026-10-09, plain's 2026-09-30
        self.assertEqual(found["generators/demo/"], "2026-10-09T05:34:57+00:00")
        self.assertEqual(found["generators/plain/"], "2026-09-30T23:59:59+00:00")
        for path in ("generators/", "compatibility/", "kinds/"):
            self.assertEqual(found[path], "2026-10-09T05:34:57+00:00", path)
        self.assertEqual(found["tags/helm/"], max("2026-10-09T05:34:57+00:00", tags_file_day()))
        self.assertEqual(found["tags/"], tags_file_day())
        for path in ("", "security/", "popularity/", "stats/", "wanted/", "playground/"):
            self.assertEqual(found[path], "", path)
        days = [found[p] for p in found if re.fullmatch("guides/[^/]+/", p)]
        self.assertEqual(found["guides/"], max(days))
        with tempfile.TemporaryDirectory() as tmp:  # a second build of the same sources
            self.assertEqual(self.sitemap(site_fixture(tmp))[0], xml)

    def test_checker_reports_missing_wrong_and_stale_dates(self):
        self.assertEqual(seo_check.check(self.out, fixture=True), [])
        with tempfile.TemporaryDirectory() as tmp:
            out = shutil.copytree(self.out, os.path.join(tmp, "out"))
            xml = self.sitemap(out)[0]

            def entry(path, day):
                nonlocal xml
                old = re.search(rf"<loc>https://kadet-hub.org/{re.escape(path)}</loc>(\s*<lastmod>.*?</lastmod>)?", xml)
                self.assertTrue(old, path)
                new = f"<loc>https://kadet-hub.org/{path}</loc>" + (f"<lastmod>{day}</lastmod>" if day else "")
                xml = xml.replace(old.group(), new)
            for path, day in (("guides/verify-oci/", ""), ("generators/", ""), ("tags/helm/", ""), ("kinds/", ""),
                              ("stats/", "2026-10-09"), ("about/", "soon"), ("privacy/", "2999-01-01"),
                              ("generators/demo/", "2026-10-09T05:34:56+00:00"), ("quickstart/", "2026-01-01")):
                entry(path, day)
            with open(os.path.join(out, "sitemap.xml"), "w", encoding="utf-8") as f:
                f.write(xml)
            lines = [line for line in seo_check.check(out, fixture=True) if line.startswith("CAT-83b")]
            os.remove(os.path.join(out, "catalog.json"))
            without = seo_check.check(out, fixture=True)
        quickstart = re.search(r"^lastmod: (\S+)$", read(SITE, "content", "quickstart.md"), re.MULTILINE).group(1)
        guide = re.search(r"^lastmod: (\S+)$", read(SITE, "content", "guides", "verify-oci.md"), re.MULTILINE).group(1)
        self.assertEqual(sorted(lines), sorted([
            "CAT-83b: about/index.html: lastmod soon is no W3C date",
            "CAT-83b: generators/index.html: no lastmod in sitemap.xml",
            "CAT-83b: generators/demo/index.html: lastmod 2026-10-09T05:34:56+00:00 is older than the version published at 2026-10-09T05:34:57+00:00",
            "CAT-83b: guides/verify-oci/index.html: no lastmod in sitemap.xml",
            f"CAT-83b: guides/verify-oci/index.html: TechArticle dateModified {guide} is not the day of the sitemap's lastmod none",
            "CAT-83b: kinds/index.html: no lastmod in sitemap.xml",
            "CAT-83b: privacy/index.html: lastmod 2999-01-01 is in the future",
            f"CAT-83b: quickstart/index.html: TechArticle dateModified {quickstart} is not the day of the sitemap's lastmod 2026-01-01",
            "CAT-83b: stats/index.html: lastmod 2026-10-09 on a page that nothing dates",
            "CAT-83b: tags/helm/index.html: no lastmod in sitemap.xml",
        ]))
        self.assertTrue([line for line in without if line.startswith("CAT-83b: catalog.json: not read:")])

    def test_a_tag_without_generators_and_a_recipe_without_a_page_pass(self):
        """CAT-83b: what real index data can hold stops no deploy, also in a shallow clone without git dates."""
        index = {"serial": 1, "generators": {"demo": {"1.0.0": record("a", tags=("helm",))},
                                             "gone": {"1.0.0": record("b", yanked="entry removed", tags=("ci",))}},
                 "recipes": {"no-page-yet": {"1.0.0": dict(record("c"), generators=[])}}}
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp)
            _, found = self.sitemap(out)
            self.assertEqual([line for line in seo_check.check(out, fixture=True) if line.startswith("CAT-83b")], [])
        self.assertEqual(found["tags/database/"], tags_file_day())  # no generator has had the tag

    def test_kind_and_recipe_pages_follow_the_published_time(self):
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")  # after every front matter date
        day = now.replace("Z", "+00:00")
        index = copy.deepcopy(LISTED_INDEX)
        index["recipes"]["cert-manager"]["1.1.0"]["published"] = now
        cm = [{"group": "", "version": "v1", "kind": "ConfigMap"}]
        index["generators"].update({"one": {"1.0.0": dict(record("a"), kinds=cm)},
                                    "two": {"1.0.0": dict(record("b"), kinds=cm, published=now)}})
        with tempfile.TemporaryDirectory() as tmp:
            out = build(index, tmp, recipe_layers(os.path.join(tmp, "artifacts")))
            _, found = self.sitemap(out)
        for path in ("kinds/core/configmap/", "generators/two/", "generators/", "recipes/cert-manager/", "recipes/"):
            self.assertEqual(found[path], day, path)


class Schedule(unittest.TestCase):
    def test_two_daily_runs(self):  # CAT-36h
        with open(os.path.join(HERE, "..", ".github", "workflows", "release.yml"), encoding="utf-8") as f:
            crons = re.findall(r'^    - cron: "([^"]+)"', f.read(), re.MULTILINE)
        self.assertEqual(crons, ["17 4 * * *", "47 10 * * *"])


if __name__ == "__main__":
    if sys.argv[1:2] == ["site"]:  # CI-6: the Site fixture's build, for seo-guard
        os.makedirs(sys.argv[2])
        print(site_fixture(os.path.abspath(sys.argv[2])))
    else:
        unittest.main()

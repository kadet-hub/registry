# Kapitan generator marketplace: Catalog, Guides, quickstart and demo

Status: Approved
Code: `catalog/site/content/guides/`, `catalog/site/content/quickstart.md`, `catalog/site/assets/diagrams/`, `demo/`, `catalog/site/content/try.md`, `catalog/site/layouts/try.html`, `.github/workflows/try.yml`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the quickstart, the demo at `/try/`, the guides and their diagrams.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-checks.md](catalog-checks.md) CAT-83a (raise `lastmod` when the text changes)
- [catalog-titles.md](catalog-titles.md) CAT-11m and CAT-11p (titles and the answer-first guides)

## Quickstart

- CAT-40: The site MUST have a page at `/quickstart/` that takes a reader
  from an empty directory to the web UI of the uptime-kuma recipe on a new
  kind cluster, in this order: create the cluster, install Kapitan, write
  the project, verify the recipe, compile, apply, open the app, delete
  the cluster. Every step MUST say what its commands do. The fetch
  inventory, the include snippet, the verify command, the compile
  commands and, for a version that includes recipes, their pull commands
  MUST be the ones `/recipes/uptime-kuma/` shows (CAT-37c, CAT-38).

  A reader who arrives from a post on Helm or Kustomize had no path from
  reading to a running app: the recipe pages assume Kapitan is installed
  and show the fetch inventory without the project around it. uptime-kuma
  is a published recipe with a web UI and little else: one image, a
  StatefulSet and a Service, no prerequisite and no parameter to set.
  miniflux, the other candidate, needs two password refs, and so a ref
  backend, and runs PostgreSQL next to it.

  The layout calls the recipe page's partial for `uptime-kuma`, so a new
  recipe version changes both pages in the same build and the quickstart
  has no fetch inventory of its own. When the index lists no version of
  the recipe, or its latest version pins a yanked generator, the page
  shows no steps and links the recipe page. Failing the build instead
  would also keep a yank off every other page.

  Kapitan is installed with the command of `docs/consumers.md`, plus
  `--with oras` for the `oci` fetch, as that document says for compiling
  a recipe locally. The command pins Python 3.13, the sandbox's version.
  Kapitan 0.36.3 requires `regex<2025`, and regex 2024.11.6 has wheels up
  to CPython 3.13, so on Python 3.14 uv builds it from source, which needs
  a C compiler and Python's headers. On a host whose `python3` is 3.14,
  the command without `--python` stopped with `fatal error: Python.h: No
  such file or directory` on 2026-11-05. `docs/consumers.md` pins it the
  same way.

  The project uses the omegaconf backend, as "Using a recipe" in
  kadet-hub/recipes does. The files are written with `cat` and a quoted
  heredoc, so every step is a command to paste. The verify step is the
  recipe page's `gh attestation verify`, which needs `gh` logged in. It
  checks neither the index nor the generator the recipe pins, and the
  page links "Verifying a recipe by hand" in `docs/consumers.md` for both.
  The first compile command exits with status 1, as the recipe page says.
  The recipe renders no Namespace, so the apply step creates it.

  The registry's only kind job is `renders` in `gate.yml` (REC-9). It runs
  on entry pull requests from `main`, holds `contents: read` and starts no
  pod, so the quickstart does not fit in it. The catalog tests build from
  fixtures whose digests ghcr.io does not serve, and the page's real
  commands exist only in the release build. The run on kind is therefore
  manual.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_commands`,
    `Quickstart.test_without_a_usable_version`, `Site.test_quickstart_linked`);
    manual: the ten code blocks of the page, built from index serial 113
    and kadet-hub/recipes at `a7ddcbb`, run in order in one bash session
    with an empty home directory on 2026-11-05. Every block succeeded; the
    first compile command failed with `No such file or directory:
    .../compiled`, as the page says. The pod was ready 214
    seconds after `kind create cluster` started, with the kind node image
    already on the host and Python, Kapitan and the Uptime Kuma image
    downloaded. `http://localhost:3001` showed "Create your admin account";
    the port-forward ran in the background for that check.
  - Since: #540; pull commands of included recipes: #536

- CAT-40a: The site navigation MUST link the quickstart as its first
  entry, and every recipe page MUST link it under "Fetching it".

  "Use a generator" points to `docs/consumers.md` on GitHub, which starts
  with the consumer workflow. The quickstart comes before it because it ends with
  a running app, and the workflow is the step after.

  - Test: `catalog/test_catalog.py` (`Site.test_quickstart_linked`)
  - Since: #540

- CAT-40b: The quickstart MUST have the sections "Coming from Helm?" and
  "Coming from Kustomize?". The first MUST link the guides
  `helm-chart-vs-kapitan-inventory`, `same-app` and
  `bitnami-chart-alternatives`, the second `same-app` and every guide
  whose name starts with `kustomize-`.

  The sections map what such a reader knows to what the quickstart did,
  and link the guides that compare the tools on real charts.

  - Test: `catalog/test_catalog.py` (`Site.test_quickstart_linked`)
  - Since: #540

## Demo

The quickstart needs Docker, kind, kubectl, uv and a logged-in `gh`, and
the playground hides the command line. Neither suits a reader who has
Docker or Podman, does not know Kapitan and wants to see a result before
installing anything. `/try/` is for that reader, and other places link it.

The demo is a Python package in `demo/` without dependencies. `uvx` in
Kapitan's own image, which exists for x86_64 and arm64, fetches it from
GitHub's archive of this repository. The package pulls the uptime-kuma
recipe and the generator it pins, compiles them with the image's Kapitan,
prints the manifests and asks for another volume size. kadet-hub publishes
no image for the demo.

Kapitan 0.36.3's image lacks `oras`, which its `oci` fetch needs. The
demo therefore pulls the two artifacts itself and compares each manifest
and layer with its digest, which Kapitan's `--fetch` does not do (RISK-4).

| Alternative | Why not |
|---|---|
| An image `ghcr.io/kadet-hub/try` | The command would be shorter. The release workflow would have to build and sign it for two architectures, kadet-hub would redistribute Debian and Python packages with their licence duties (PUB-14a), and a pull request could not run the page's command, because the image exists only after the merge. |
| `docker build` from a Git URL | Podman clones it with the host's `git`, which the reader may not have, and `docker image rm` leaves the build cache behind. |
| uv's image with Kapitan from PyPI | It downloads about 120 MB where Kapitan's image takes about 220 MB, but needs a second lock of 85 packages. `jsonnet` has no arm64 wheel and had to be left out of it. |
| The sandbox image (PUB-6) | It exists for x86_64 only and measures about 206 MB compressed. |

Related: CAT-40, CAT-42, PG-1, DEC-5.

- CAT-85: The site MUST have a page at `/try/` whose first command, run
  with Docker or Podman and nothing else installed, prints the manifests
  of the uptime-kuma recipe, reads another volume size and prints the
  changed line.

  The command carries the last commit that changed `demo/`, which
  `catalog/build` reads from the Git history, and the image of
  `demo/image.env` by tag and digest. The image name includes `docker.io`,
  because Podman does not resolve a short name everywhere. The page links
  the source of everything the command runs. For files of this repository
  it links them at that commit.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_try`);
    `.github/workflows/try.yml` (`demo/check`)
  - Since: #796

- CAT-85e: The demo MUST stop when a manifest or layer it pulls does not
  have the digest of its pin.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_try_checks_digests`)
  - Since: #796

- CAT-85a: The page MUST say in two sentences what kadet-hub is and for
  whom it is not the right tool, and MUST say that the demo does not check
  the signatures of the recipe and the generator.

  Checking them needs `gh` and a GitHub login (CAT-40). The container gets
  no directory of the host, and the page links the quickstart for the
  verification.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_try`)
  - Since: #796

- CAT-85b: When the index lists the recipe version the demo pins, or the
  generator that version pins, as yanked, the page MUST show a warning
  that links the playground, and none of its sections.

  The times describe commands the page then does not show, so they go
  with them, and so does "Next".

  Renovate moves the pin in `demo/` (REG-7), so the page can lag behind a
  yank by days. Failing the build would keep the yank off every other
  page, as for CAT-40.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_try_yanked`)
  - Since: #796

- CAT-85c: A workflow MUST run the commands of the built page, on every
  pull request that changes the demo or its page and daily, and MUST fail
  when the first manifests take more than 300 seconds.

  `demo/check` reads the commands from the page's HTML, so a command cannot
  change without being run. It runs the first one on a terminal and
  compares the changed lines with those the page shows. Jobs run with
  Docker on x86_64 and arm64 and with Podman on x86_64. The Docker job on
  x86_64 also runs the kind section up to the web UI. The daily run
  notices a package, image or archive that is gone. When it fails, it opens
  one issue or updates the open one. The limit backs the "five minutes"
  in the page's title.

  - Test: `.github/workflows/try.yml`
  - Since: #796

- CAT-85d: The hero of `/`, the quickstart, the playground and `README.md`
  MUST link `/try/`.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_try_linked`)
  - Since: #796

### Measured times

From the start of the command to the first prompt, with no image pulled
before, on 2026-12-18. `demo/check` measured all of them.

| Machine | Seconds | MB received by the host |
|---|---|---|
| `ubuntu-24.04`, Docker | 21 | 228 |
| `ubuntu-24.04`, Podman | 23 | 227 |
| `ubuntu-24.04-arm`, Docker | 21 | 217 |
| x86_64 workstation with 24 threads, fresh `docker:29-dind` container | 45 | 232 |
| the same, incoming traffic limited to 16 Mbit/s with `tc` | 145 | 253 |

Kapitan's image is 215 MB compressed for x86_64 and 204 MB for arm64, the
recipe and the generator together about 8 MB. The limit drops packets, so
the last row includes retransmissions. At 300 seconds, 253 MB need a
connection of about 7 Mbit/s (253 × 8 / 300), without the time to unpack
and compile. On `ubuntu-24.04` the kind section, from creating the cluster
to the web UI, took 80 seconds. macOS and Windows have not been tried.

## Guides

- CAT-24: The guide "Writing a Kapitan generator" MUST have a section
  "Generator contract" at `#generator-contract` that states what `main()`
  receives and returns, how a target wires a generator, and the
  conventions for the inventory key, output file names and the
  precedence of defaults, `spec` and flat keys, and that links the gate
  requirements on imports, programs, network, determinism, output and
  schemas.

  Upstream has asked for this contract since 2023
  ([kapicorp/kapitan#975](https://github.com/kapicorp/kapitan/issues/975));
  the answer there links the anchor, so it stays stable like the URLs of
  CAT-5. The Kapitan behaviour the section states is that of the pinned
  0.36.3 (`kapitan/inputs/kadet.py`). The conventions are those of
  kadet-hub/generators, which the gate does not check. Gate rules are
  linked to their requirement, not restated, as CAT-18 has the guides do.

  - Test: `catalog/test_catalog.py`
  - Since: #157

- CAT-35: The guide "How kadet-hub works" at `/guides/how-kadet-hub-works/`
  MUST show the overview and the processes of listing, release,
  consumption, upstream update and withdrawal each as a diagram followed by
  a numbered list that states the same steps without it. Requirement IDs
  MUST appear only in the table of gate stages, linked to their spec
  section.

  The home page section of CAT-11b, the author and consumer guides and the
  incident runbook each describe one area. How the areas hand over (a tag
  becomes a Renovate bump, the bump runs the gate, the merge starts a
  release, the release a consumer pull request) was written down nowhere
  in one place. Readers of the catalog are not expected to know the
  requirement IDs, so the text names checks instead and the stage table
  links the IDs for those who follow up.

  - Test: `catalog/test_catalog.py` (`test_how_kadet_hub_works`)
  - Since: #257

- CAT-81: `/about/` MUST say how the guides are tested, in statements a
  reader can check in the repositories it links, and MUST name no person.
  The footer of every page MUST link it.

  Guides and posts are signed "kadet-hub maintainers" (CAT-11g, CAT-36a),
  and the operator decided on 2026-11-29 that the page names no person
  either. It says where the code of a guide runs and which checks the
  catalog's own tests apply to every guide.

  - Test: `catalog/test_catalog.py` (`Site.test_about_page`)
  - Since: #736

## Diagrams

- CAT-35a: Every diagram MUST be an SVG under
  `catalog/site/assets/diagrams/` rendered by Graphviz `dot` from the
  `.dot` file next to it, inlined into the page in a `<figure role="img">`
  named by a `<title>` and described by a `<desc>` in the SVG, and MUST
  contain no `<style>` element, `style` attribute, `<script>` element,
  event handler attribute or `href` to another document.

  The CSP (`style-src 'self'`) blocks a `<style>` element and a `style`
  attribute inside an inline SVG; presentation attributes and the rules
  of `style.css` for SVG classes apply. Inline, the diagrams take their
  colours from the tokens and follow both the system scheme and the
  toggle; an SVG loaded through `<img>` sees neither `style.css` nor
  `data-theme`. Graphviz writes presentation attributes only, turns
  `style=dashed` into `stroke-dasharray`, and passes a node's or edge's
  `class` through to its `<g>`; checked with Graphviz 14.1.4. Mermaid
  renders in the browser and would add a script; Hugo's GoAT sets `style`
  on its text elements (checked with Hugo 0.167.0); mermaid-cli and D2
  were not checked. A hand-written SVG would need a manual relayout on
  every process change.

  The SVG is committed as `dot` writes it, so neither CI nor the release
  needs Graphviz; `render` in the same directory regenerates every SVG,
  and each `.dot` names the Graphviz version that rendered it. CI does
  not re-render and compare: the runner image has no Graphviz, and another
  version changes the output without a change to the source (Graphviz
  16.1.0 moves coordinates in every one of the six SVGs). The test checks the constraints
  above on every committed SVG, which also catches a hand edit or another
  tool's output.

  The diagrams carry classes and no colour; `style.css` colours the
  classes. The normal flow is indigo: nodes on `--accent-bg` with an
  `--accent` edge, lines and arrowheads in `--accent`, text in `--text`.
  An attested or signed result is teal, on `--teal-bg` with a
  `--teal-line` edge. A failure path or a stop is orange, on `--signal`
  lines and `--signal-bg` nodes with `--signal-text`, and also dashed and
  labelled, so colour never carries the meaning alone. A cluster stands
  on `--bg-subtle` with its label in `--text-muted`. Nodes have rounded
  corners. `pointer-events: none` keeps the `<title>` that
  `dot` writes for every node and edge from showing as a tooltip. Every
  diagram runs top to bottom and is at most 340 pt wide, so at a 360 px
  viewport it shrinks to the 328 px column with 12 pt labels at about
  12 px, and the page does not scroll sideways; the figure would scroll
  inside itself if a diagram outgrew the column. On wide screens a diagram
  keeps its natural size, at most 453 px wide.

  The shortcode `diagram` has a Markdown template that writes nothing, and
  the guide's Markdown variant renders shortcodes, so the variant (CAT-28)
  holds the text without the figures.

  - Test: `catalog/test_catalog.py` (`test_how_kadet_hub_works`,
    `test_diagram_svgs`); `test_seo` checks the page (CAT-11d); manual:
    the page in Chromium at 375 px and 1280 px, light and dark
  - Since: #257

- CAT-35b: Every diagram MUST be rendered by `assets/diagrams/render`,
  which measures its labels in Manrope Medium.

  The six diagrams share their look in this one script: node, edge and
  graph settings, rounded nodes, 12 pt labels in Manrope Medium. `dot`
  measures the labels with Pango, which reads no WOFF2, so `render` takes
  the TTF the site's WOFF2 is cut from (CAT-60), checks its SHA-256 and
  shows it to fontconfig for the run only. Without the font `dot` falls
  back to another face without failing, and the boxes no longer fit
  their text, so `render` fails when its log does not name Manrope
  Medium.

  - Test: `catalog/test_catalog.py` (`Diagrams.test_diagram_svgs`: every
    `.dot` names the Graphviz version that rendered it and holds no
    colour); manual: `render` run in the merge request
  - Since: #711

- CAT-35c: A label of a diagram MUST NOT touch a line, a node or another
  label.

  `dot` has no setting for it, so the `.dot` files hold what keeps text
  off lines: an edge label carries three spaces on either side, since
  `dot` reserves the label's box next to the edge; nodes of one flow
  share a group, which keeps the flow straight; where several steps fail
  into one outcome, each step has a point on its rank and the points form
  one dashed line that carries the label once; a cluster's label stands
  on the side where no edge enters the cluster.

  An edge label and a cluster label keep at least 4 pt from every edge
  line and arrowhead, every node outline and every other label, measured
  on the box of their glyphs in Manrope Medium at the diagrams' 12 pt. A
  node label lies inside its own node's outline. In the six diagrams of
  the preview build, measured in Chrome 156 on 2026-11-22, the closest
  gap is 4.69 pt, between "passes" and its own edge in `upstream.svg`,
  and every node label stands at least 6 pt inside the box of its node.

  - Test: `catalog/browser.mjs` through `InChrome.test_rendered_pages`:
    in every SVG of the guide, these 4 pt around each edge and cluster
    label, measured to the lines' centre, and each node label inside its
    node's outline
  - Since: #711

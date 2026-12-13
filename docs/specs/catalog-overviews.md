# Kapitan generator marketplace: Catalog, Kinds, tags, requests, statistics and image reports

Status: Approved
Code: `catalog/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the pages that list something over all generators and recipes: `/kinds/`, `/tags/`, `/wanted/`, `/stats/`, `/security/`.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-generators.md](catalog-generators.md) CAT-22, CAT-26 (the card, and generators without a listed version)

## Tags and kinds

- CAT-18: The site MUST have a page per tag at `/tags/<tag>/` with the tag's
  definition from `policy/tags.yaml` and the cards of every generator that
  carries it, an Atom feed of published versions at `/index.xml`, an
  `og:image` on every page, and guides under `/guides/`.

  Tag pages are landing pages for searches such as "Kapitan Kubernetes
  generator"; they reuse the tag definitions and the card markup instead
  of copying them. The feed lists one entry per published version, newest
  first, linking its permalink (CAT-17). Titles and summaries in the
  feed pass through the control-character filter of `llms.txt`, so a
  description listed before QA-5a cannot make it invalid XML. The guides
  (CAT-36e) link the reference documents instead of repeating them.

  - Test: `catalog/test_catalog.py`
  - Since: #55, #232

- CAT-29: The site MUST list at `/kinds/` every Kubernetes kind of each
  generator's latest listed version, by API group and, for an apiVersion
  without a group, by version, each with links to its
  generators, labelled "rendered by" for kinds from the version's `kinds`
  record (PUB-10) and "schema shipped by" for kinds read from the SBOM of a
  version without that record.

  People look for a generator by what it renders, such as "which
  generator renders HTTPRoute?", and neither descriptions nor tags name
  kinds. The `kinds` record names what the fixture output renders, with
  the kind's case. Versions published before PUB-10 have no record; for
  them the kinds come from the attested SBOM (PUB-8), which lists every
  schema the version ships as `schemas/<group>/<kind>_<version>.json`
  (QA-7) and which the catalog job already holds for every listed version
  (CAT-14). A generator's kinds come from one source: the record when its
  latest listed version has one, the SBOM otherwise. A version without
  either, published before #47, has no kinds.

  A shipped schema is evidence of a kind the generator is meant to
  render, not that its fixture renders it, hence the separate label.
  Measured on 2026-10-15 on the fixtures of kadet-hub/generators at
  e4891e8: of 237 rendered combinations of group, kind and version, 232
  had a shipped schema; the other five are kind's `kind.x-k8s.io` Cluster
  and loki's four `loki.grafana.com` kinds, which ship no schemas. Of 297
  shipped schemas, 65 were not rendered by the fixture: 64 Talos config
  documents of talos and one kind of kserve.

  Only schema files directly under a group directory of `schemas/` count,
  the directory every generator with schemas names in its manifest. CRD
  files under `schemas/<group>/crds/` (QA-12) and `schemas/terraform/`
  (QA-8) are not counted; Terraform resource types are inside the
  extracts and the record holds only documents with `apiVersion` and
  `kind`, so Terraform generators have no kinds. File names carry the
  kind in lower case, so a kind known only from them shows as
  `httproute`. Group, kind and version from either source must match
  `[a-z0-9]` name patterns (`[A-Za-z0-9]` for a recorded kind), so neither
  can put a path segment or markup into a page. QA-7 files the schemas of
  every apiVersion without a group under `core`, the core group's `v1`
  as well as Talos machine config's `v1alpha1`, so the index splits that
  directory by version: `v1` is the section `core`, any other version a
  section named by the version, such as `v1alpha1`.

  - Test: `catalog/test_catalog.py`
  - Since: #235, #247

- CAT-29c: `/kinds/` MUST list the sections of the groups that the QA-10
  kube-apiserver serves without CRDs under "Kubernetes built-in APIs" and
  every other section under "Custom resources and other APIs", and MUST
  name a section's software there when the `schemas/sources.yaml` (QA-7)
  of the generators with kinds in it names exactly one for its group.

  Bare group names such as `apps`, `batch` or `policy` read like projects
  of their own, and the `k8s.io` suffix does not mean built in: Gateway
  API (`gateway.networking.k8s.io`) and the Vertical Pod Autoscaler
  (`autoscaling.k8s.io`) are CRDs. The built-in set is the one QA-10
  decides by discovery. The catalog job has no API server, so `BUILTIN`
  in `catalog/view.py` lists the 22 groups kube-apiserver v1.37.1 serves,
  with `core` for the core group. A test starts the QA-10 server in the
  sandbox image and compares its served groups with the list, so a
  Kubernetes bump in `sandbox/Dockerfile` that adds or removes a group
  fails gate-selftest until the list follows. Talos's `v1alpha1` is not
  served and lists among the other APIs, with the note that its
  apiVersion has no group.

  The index does not map a group to its software: the QA-7 result in a
  version's `compatibility` record names software, version and source of
  the schema groups the fixture used, without the group. The artifact
  holds the map. QA-7 requires a `sources.yaml` entry for every schema group, and
  the catalog job already fetches the artifact layer of each generator's
  latest listed version for its README (CAT-7). For a kind of that
  version the software is the `software` of the entry
  `<group>/<version>` if the file has one, else of `<group>`, so
  `core/v1alpha1` names Talos for the `v1alpha1` section. A section is
  labelled when its generators name exactly one software other than
  `Kubernetes`, the source of the built-in schemas. kubevirt thus labels
  `snapshot.storage.k8s.io` with Kubernetes CSI external-snapshotter and
  `cdi.kubevirt.io` with KubeVirt Containerized Data Importer (CDI), and
  certmanager labels `trust.cert-manager.io` with trust-manager.

  A group without an entry names nothing, and neither does a generator
  whose layer the build could not fetch, so such a group shows alone
  unless another generator names it. Before #370 the label was
  inferred from `compatibility` when it named one software other than
  `Kubernetes`. That lent the software of one used group to every group
  of the generator, and the generators with two or more CRD sources left
  all their groups bare.

  `view.py` uses the standard library only, so it reads `sources.yaml`
  in the block form every listed one has: an entry key at the start of a
  line and `software: <name>` two spaces in below it. A file with a
  top-level line or a `software` line in another form names nothing, so
  a misread file leaves its groups bare and never lends a name to the
  wrong group. `catalog.json` keeps each generator's map as `sources`,
  and the build pulls a layer again only when the previous build has no
  `sources` for its digest (CAT-23).

  Measured on 2026-10-25 on the index of serial 61 and the layers of its
  latest listed versions: the rule labels all 47 other sections, 25 with
  the name the inference gave them and 22 that the inference left bare.

  - Test: `catalog/test_catalog.py`, `sandbox/test_apiserver_check.py`
  - Since: #247, #370

- CAT-29d: Under "Custom resources and other APIs" (CAT-29c), `/kinds/`
  MUST group the sections by domain, the last two DNS labels of the group,
  and MUST sort the domains and, within a domain, the groups alphabetically.
  A domain with one group MUST keep that group's heading. A domain with two
  or more groups MUST have an `h3` heading with the domain and an `h4`
  heading per group. Every group MUST keep its anchor `#<group>`, and a
  domain with two or more groups MUST have the anchor `#domain-<domain>`.

  A project often ships several API groups, such as KubeVirt's
  `kubevirt.io`, `cdi.kubevirt.io` and `pool.kubevirt.io`, and a flat list
  of the groups scatters them. The domain heading names the software of
  its groups (CAT-29c), each name once and joined with `, `, and the group
  headings below it carry no name. `autoscaling.k8s.io`,
  `gateway.networking.k8s.io` and `snapshot.storage.k8s.io` share
  `k8s.io` and stay in this section, since built in is what CAT-29c
  decides, not the suffix. A section without a dot, such as `v1alpha1`, is
  its own domain. A domain with one group sorts by the domain, so
  `k8s.cni.cncf.io` stands among the `c` domains. The rule does not
  consult the public suffix list, and no listed group has a suffix such as
  `co.uk`.

  The domain anchor has the `domain-` prefix because the domain is often a
  group as well, such as `kubevirt.io` or `cert-manager.io`, and the anchor
  of that group has existed since CAT-29. The grouping is done by the
  template. The `kinds` and `sections` fields of `catalog.json` stay as
  CAT-34e documents them, and the kind pages keep `/kinds/<group>/<kind>/`
  (CAT-29b).

  - Test: `catalog/test_catalog.py`
  - Since: #369

- CAT-29b: A kind that two or more listed generators render (PUB-10)
  MUST have a page at `/kinds/<section>/<kind>/` with each apiVersion, the
  cards of those generators and the generators that only ship a schema
  for it. No other kind has a page. Such a page MUST keep its URL while
  the kind has two or more such generators, and `sitemap.xml` MUST list
  it.

  The section is that of CAT-29: the group, `core` for `v1` without a
  group, the version for any other apiVersion without a group. A core
  kind keeps `/kinds/core/<kind>/`, and a kind of the same name in
  `v1alpha1` gets `/kinds/v1alpha1/<kind>/`, so the two never share a
  page. Within a named group a kind is one resource in every version, so
  its page lists each apiVersion.

  The URL takes the kind in lower case, so a page keeps its URL whatever
  case the record has. A page for one generator repeats that generator's
  page: with the SBOM kinds of 2026-10-15, 286 of 291 kinds had one
  generator. Kinds known only from a shipped schema do not count toward
  the two, so a page states only what the fixtures render. A page
  appears with the second generator that renders the kind and disappears
  when fewer than two do; the index links it while it exists, and Hugo's
  sitemap lists exactly the pages that exist. On 2026-10-15 no listed
  version had a `kinds` record, so the site had the index and no kind
  page.

  A page links no upstream API reference, because the schema sources of
  `sources.yaml` are not in the index per group (CAT-29c). The site
  navigation links `/kinds/`. Title and description stay within
  CAT-11 for any length of kind and group: the title drops its suffix and
  then the group, and the description is cut at 160 characters, so a long
  CRD group such as Crossplane's `insights.azure.upbound.io` cannot stop
  the deploy (CAT-11d).

  - Test: `catalog/test_catalog.py`
  - Since: #235, #247

- CAT-29a: The search of `/generators/` MUST match the kind names (CAT-29) of
  each card's latest listed version, from either source.

  Search compares in lower case, so "HTTPRoute" finds the generators of
  every `httproute`, in any group. The search field says so in its
  placeholder, "Search <n> generators or kinds".

  - Test: `catalog/test_catalog.py` (partial: the search text in the
    markup; the matching runs in the browser)
  - Since: #235; at `/generators/`: #710

- CAT-29e: The search of `/generators/` MUST match the software names the card
  shows under "Built for", from the latest listed version's
  `compatibility` (CAT-15).

  A card that says "Chainsaw 0.2.15" has to come up for "chain". Before
  this, only the name, the description and the kinds were searched, so
  the kubernetes generator, which writes Chainsaw step templates but
  names Chainsaw only under Built for, did not.

  - Test: `catalog/test_catalog.py::test_search_matches_built_for`
  - Since: #421; at `/generators/`: #710

## Requests and statistics

- CAT-31: The site MUST have a page at `/wanted/` that lists every open
  issue of the registry with the label `generator-request`, each with its
  title linked to the issue, its 👍 count and the date of its last
  activity, most 👍 first and, among equal counts, the oldest issue first.
  The home page MUST link the page next to "Request a generator".

  The request form (CAT-12) sets the label. Without a list of open
  requests, an author looking for something to write has to search the
  tracker, and a visitor with the same wish opens a second issue instead of
  adding a 👍 to the first. A 👍 on the issue counts as it does on a
  generator's discussion (CAT-20).

  The catalog job reads the issues at build time with `gh api` from
  `/repos/<owner>/registry/issues?labels=generator-request&state=open`,
  leaving out pull requests, with `issues: read`. "Last activity" is the
  issue's `updated_at`; the page also shows the date the issue was opened,
  since that breaks ties. The release workflow runs daily, so the list is
  at most a day old. An offline build reads the list from `CATALOG_WANTED`.

  Titles come from whoever opened the issue. The page shows each title as
  text through Hugo's escaping, without the control characters of CAT-27
  (`_partials/text.html`) and without the form's `[request] ` prefix, and
  shows nothing of the body. The link is built from the issue number.

  Without an open request the page says so and links the form. When the
  issues cannot be read, the job warns and the page says the list was not
  read, so a failed lookup does not read as "nothing wanted".

  - Test: `catalog/test_catalog.py`
  - Since: #245

- CAT-41: `/wanted/` MUST also list every open issue of kadet-hub/recipes
  with the label `recipe-request`, in a section of its own, with the
  fields, order and states of CAT-31. kadet-hub/recipes MUST have the
  issue form `.github/ISSUE_TEMPLATE/recipe-request.yml`, which sets that
  label and asks for the application, the Helm chart or Docker Compose
  file a recipe would rebuild, and why the requester needs it.

  A reader who looks for an application that has no recipe had no place
  to ask for one: the page took generator requests only.
  The form is in kadet-hub/recipes, where recipes are written and
  reviewed, as CAT-21 sends feature requests to the source repository. Its
  title starts with `[request] ` like the generator form's, so the page
  strips the same prefix.

  The catalog job reads the issues with the call of CAT-31 on
  `/repos/<owner>/recipes/issues?labels=recipe-request&state=open`. The
  repository is public, and the job's token already reads
  `/repos/<owner>/generators` for the stars, so the job needs no new
  permission. An offline build reads the list from
  `CATALOG_WANTED_RECIPES`. Each section has its own empty and unread
  state, so a failed lookup of one list leaves the other as it is.

  GitHub applies a form's label only when the label exists in the
  repository, so `recipe-request` has to exist in kadet-hub/recipes before
  the form is used.

  - Test: `catalog/test_catalog.py` (`Site.test_wanted_page`,
    `Site.test_wanted_page_without_requests`); manual: an issue opened
    with the form in kadet-hub/recipes carries `recipe-request`
  - Since: #540

- CAT-33: The site MUST have a page at `/stats/` with a section for the
  pulls of every generator, one for the versions published and yanked per
  month, and one for the entry pull requests the gate rejected, by
  requirement. The page MUST name its data sources and build time, and
  the footer and `/llms.txt` MUST link it.

  Cards and the popularity page show numbers per generator; nothing showed
  them across the registry, or how often the gate turns an entry away. Each
  section is an `h2` with tables (CAT-9, CAT-11b). The page has no Markdown
  variant (CAT-28). It shows no visitor numbers: the page views stay on the
  GoatCounter instance of CAT-25, and the build does not read them.

  Pulls are the totals the build already reads for CAT-23, most first; a
  package page that could not be read shows "not read" and adds nothing to
  the total. The previous build's `catalog.json` holds one total per
  generator, that build's, and no series, so the page shows no history.

  A version counts in the month of its `published` time in the index
  (PUB-4). The index records a yank with its reason and without a time, so
  a yanked version counts as yanked in the month it was published, and the
  page says so.

  The catalog job reads every pull request of the registry with one
  paginated `gh api graphql` query, with `pull-requests: read`: the paths
  it changes (the first 100) and each comment with its author, body and
  edit history. The gate keeps one comment per pull request and edits it on
  every run (REV-2), so the edit history holds one version per run. An entry
  pull request changes a file `generators/<name>.yaml` and has a gate
  comment: a comment by `github-actions` that starts with the marker
  `<!-- kadet-hub-gate -->`; a comment by anyone else with the marker does
  not count. It is rejected when one version of its comment reads
  `**gate: failed**`. An offline build reads the pull requests from
  `CATALOG_GATE`. When they cannot be read, the job warns and the section
  says the results were not read.

  The comment job writes `New entry; source tree:` or `Code diff since the
  approved version:` above the report, from the gate's `entry.json`. A pull
  request with a compare link in one version is an update, one with a
  source tree a new entry, and any other, such as a removal or a pull
  request the gate stopped before writing `entry.json`, is "other".

  The gate prints a finding as a line that starts with its requirement ID,
  such as `CMP-5: output differs with --cache on omegaconf:`, and prints
  lines of the same form for checks that passed: `QA-6: tag <tag>:
  <evidence>`, `QA-7`, `QA-8`, `QA-10` and `QA-11: validated against`,
  `CMP-4: krab <result>` and `SEC-12: declared`. Its section `## Output
  diff` holds no finding: SEC-13, the QA-7 schema changes and the approved
  version's compile, which is reported and not judged. A requirement counts
  for a rejected pull request when a failed version's report has, before
  `## Output diff`, a line that starts with `GI-`, `REG-`, `SEC-`, `QA-` or
  `CMP-`, a number, an optional letter and `: `, and is none of those pass
  lines (`PASSED` in `catalog/view.py`). In #191 that leaves CMP-5 of the
  six requirement IDs the report names. A gate change that adds a pass line
  of this form must add it to `PASSED`, or the page counts it as a reason.

  The static scan prints its findings by tool, such as `guarddog:
  threat-filesystem-destruction: 1` (SEC-2); a failed version without a
  requirement line counts as "no requirement ID in the report", and tool
  names are not mapped to requirements. A pull request counts once per
  requirement, so it can count in several rows.

  The report holds text from the entry and the generator's compile output,
  so a generator can print a line that reads like a finding. Of a comment,
  only the verdict, the kind of entry and the IDs that match the pattern
  reach `catalog.json`, and the page shows them with counts.

  On 2026-10-16 the gate had commented on 97 entry pull requests: 37 new
  entries, 59 updates and one removal. Their current comments showed one
  rejected pull request, the edit history three, one of each kind: CMP-5,
  REG-1 and REG-9, and one failed run named only GuardDog. The 36
  generators had 11,659 pulls; the 94 versions were all published in
  2026-10, one of them yanked.

  - Test: `catalog/test_catalog.py`
  - Since: #251

## Image reports

- DEC-30: The container images that generators and recipes name, the
  KubeVirt CSI driver mirror among them, pass no gate. The catalog shows
  an Artifact Hub style security report of them instead, fed by the daily
  rescan (CAT-39, SEC-19). The maintainer decided three details on
  2026-10-29:

  - The catalog job holds `actions: read`, and the rescan's artifact is
    the report's only source (CAT-39c). Scanning in the release workflow
    would avoid the permission, but the report would no longer come from
    the rescan.
  - A reference by tag without a digest is scanned at the digest the tag
    points to on the day of the scan, and the page marks it "by tag,
    digest at scan time" (CAT-39a, CAT-39b).
  - The rescan also scans every recipe at `main` of kadet-hub/recipes. A
    recipe page without a listed version reports that scan and names the
    commit (CAT-39).

- CAT-39: Every generator page and every recipe page MUST show an image
  security report for the version the page shows: the number of findings
  per severity (CRITICAL, HIGH, MEDIUM, LOW, UNKNOWN), the grade, the time
  of the scan and a link to the full report (CAT-39b). A page whose
  version has no scan result MUST say that it is not scanned, and a
  version that names no image MUST say so. Neither shows a grade. A recipe
  page with a grade MUST say next to it that the grade rates the upstream
  images the recipe pins, not the recipe, and MUST link each of these
  images to its page on Docker Hub, GitHub or Quay when it is published
  there.

  The report follows Artifact Hub's, as on its kube-prometheus-stack
  page. Artifact Hub counts every vulnerability Trivy lists in every
  result of every image of a package (`generateSummary` in
  `internal/scanner/scanner.go`). A finding is therefore one advisory in
  one package of one image, and the same advisory in two packages or two
  images counts twice. The grade is the letter of the most severe level
  with a finding: F for CRITICAL, D for HIGH, C for MEDIUM, B for LOW, `-`
  when only UNKNOWN findings are left, and A without findings
  (`SEVERITY_RATING` in `web/src/utils/data.tsx`, applied in
  `web/src/layout/common/SecurityRating.tsx`; artifacthub/hub at
  `1cd0160`). Both are adopted unchanged, with Artifact Hub's colours for
  the letters.

  The page names the counting unit, because unique advisories are fewer.
  Trivy 0.76.1 reported 65 findings, 34 of them HIGH, in the KubeVirt CSI
  driver mirror that kubevirt 1.3.2 pins, and 58 unique advisories, 31 of
  them HIGH, in the same scan on 2026-10-29.

  Artifact Hub stores no report for a package when one of its images
  fails to scan. A page with an image that could not be scanned therefore
  shows no grade and no counts. It says how many images failed and links
  the full report, which names the errors. A reference by tag whose
  manifest the registry does not know names no image and fails nothing
  (CAT-39a).

  The page shows the latest listed version (CAT-7, CAT-38), so the report
  covers that version. A recipe page without a listed version is built
  from `main` of kadet-hub/recipes (CAT-37c) and reports the rescan's
  scan of `main`, which names its commit, such as "main at
  21d393a22061". The catalog build resolves `main` again, so the page can
  show a later commit than the report.

  Readers took "grade F, 820 findings" on the Immich page for a grade of
  the recipe. The findings are in the two images Immich publishes, and
  only a new image fixes them. The full report says so, one click away,
  so the recipe page says it next to the grade. The Markdown variant
  (CAT-37b) carries the same line.

  An image without a registry host is on Docker Hub, as Docker resolves
  it. Its page is `https://hub.docker.com/_/<name>` for an official image
  under `library/` and `https://hub.docker.com/r/<repository>` otherwise.
  `https://ghcr.io/<repository>` redirects to the package page on GitHub,
  and `https://quay.io/repository/<repository>` is Quay's. The other
  registries the recipes use, `container-registry.oracle.com`,
  `docker.gitea.com` and `registry.k8s.io`, answered 404 at
  `https://<registry>/<repository>` on 2026-11-05, so their images are
  named without a link. On that day the full reports of the live recipe
  pages named 42 unique image references, 39 of them on Docker Hub,
  ghcr.io or Quay. A repository name with characters outside OCI's
  lowercase letters, digits and separators gets no link.

  - Test: `catalog/test_catalog.py` (`Security.test_report_on_the_pages`, `Security.test_recipe_at_main`, `Security.test_not_scanned`, `View.test_security_grade`, `View.test_security_of_the_shown_version`, `Security.test_upstream_images`, `View.test_image_registry_pages`)
  - Since: #417; the note on the upstream images: #540

- CAT-39a: The images of a version MUST be the references
  `<repository>:<tag>@sha256:<digest>` in its tree outside `tests/` and
  Markdown files, and the references `<registry>/<repository>:<tag>` in
  its Python files and its YAML files outside `schemas/` and `vendor/`,
  without the generator pins of REC-6. A reference by tag MUST be scanned
  at the digest the tag points to at the time of the scan.

  `scan/images.py` reads the tree the rescan already fetched (SEC-15,
  REC-14), so the list needs neither a compile nor network access. A
  recipe class file writes each image reference as one literal (RCP-66 of
  kadet-hub/recipes), which a pattern finds. Generator code builds
  references in Python, such as kubevirt's `SIG_STORAGE +
  "csi-provisioner:..."` and a literal split over two lines. The module is
  parsed with `ast`, and every string expression made of literals,
  module-level constants, `+` and f-strings is evaluated. Part of an
  expression that does not evaluate is no reference, so
  `"csi-provisioner:v6.0.2@sha256:..."` alone is not read as an image on
  Docker Hub. `tests/` holds fixture inputs and a recipe's
  `tests/values.yaml` the chart's images. Markdown documents images
  rather than naming them for a deploy.

  A reference by tag has no digest to tell it from other text, so it
  needs a registry host: `redis:7` is not read as one. Schemas and
  vendored CRDs name example images by tag, such as
  `ghcr.io/team/dashboards:v1` in the grafana generator's schemas, so tags
  are read only from code and class files. A tag the same tree pins by
  digest is that image, such as cnpg's `OPERATOR_IMAGE_NAME`, and is not
  listed twice.

  Strimzi's `kafka_image: quay.io/strimzi/kafka:1.3.0-kafka` is a prefix
  that the recipe completes with each Kafka version, and no registry
  serves it as an image. A reference by tag whose manifest the registry
  does not know (`MANIFEST_UNKNOWN`, Artifact Hub's `ErrImageNotFound`)
  therefore names no image: the full report lists it, and it does not
  block the grade. A reference by digest that fails still blocks the
  grade, as in Artifact Hub.

  The compiled fixture output holds the rendered references too. The
  rescan does not compile, and the release build does not record them, so
  versions published before such a record would have no list (CMP-4).

  `image_references()` takes the `{path: (executable, bytes)}` that
  `read_dir` and `read_tar` of `release/tree.py` return.

  On 2026-10-29 the function listed 18 references for the generators, the
  same 18 an audit made that day by means it did not record. 12 are by
  digest: kind's four `kindest/node` images, and kubevirt's mirror and
  seven `sig-storage` images. 6 are talos's references by tag, such as
  `registry.k8s.io/kube-apiserver:v1.37.1`. For the 16 recipes of
  kadet-hub/recipes at `21d393a` it listed 24 unique references, 20 by
  digest and strimzi's 4 by tag, 8 of them for the 5 recipes the registry
  lists. The audit also named 24 recipe references, but six of those are
  the `ghcr.io/kadet-hub/<generator>` dependencies of REC-6, which are
  generator artifacts rather than images. It missed miniflux's
  `miniflux/miniflux` and `postgres`, which have no registry host, and
  strimzi's references by tag.

  The KubeVirt CSI driver mirror (PUB-13) has no page of its own. It is
  scanned as an image of kubevirt, which pins it. A mirror tag that no
  listed version pins is not scanned.

  - Test: `scan/test_images.py`; `catalog/test_catalog.py` (`Security.test_by_tag`)
  - Since: #417

- CAT-39b: The site MUST have a full report at
  `/security/generators/<name>/` or `/security/recipes/<name>/` for every
  page with an image to report. It MUST list each image with its findings
  per severity and every finding with its advisory ID, severity, package,
  installed version and fixed version, or the error of an image that could
  not be scanned. An image named by tag MUST be marked "by tag, digest at
  scan time" with that digest.

  The columns are those of Artifact Hub's report table. IDs, package names,
  versions and errors come from the images and the vulnerability database,
  so they go through Hugo's escaping (CAT-3) with control characters
  removed. Findings are sorted by severity, then by ID. On 2026-10-29
  kind's four images had 3,565 findings and the nextcloud image 2,596, so
  the report is a page of its own and stays out of the catalog page and
  `catalog.json`. A report of `main` names the full commit. A recipe at
  `main` without a page in the catalog gets no report page, because no
  page would link it.

  - Test: `catalog/test_catalog.py` (`Security.test_full_report`, `Security.test_by_tag`, `Security.test_recipe_at_main`, `Security.test_seo`)
  - Since: #417

- CAT-39c: The catalog job MUST read the image report of the newest run
  of `scheduled.yml` on `main` that uploaded one, and MUST build the pages
  as not scanned when it reads none.

  The scheduled workflow has no publishing rights (GI-8). It uploads the
  report as the artifact `security-report` (SEC-19), kept for seven days.
  `catalog/build` lists the last seven runs with `gh run list --workflow
  scheduled.yml --branch main` and downloads the artifact of the first run
  that has one. Reading another run's artifacts takes `actions: read` on
  the catalog job (DEC-30). Runs on other branches are not read, so a
  workflow pushed to a branch cannot supply the report.

  The rescan is scheduled six minutes after the release, but GitHub starts
  scheduled runs late: from 2026-10-27 to 2026-10-29 both started between
  09:52 and 10:58 UTC, the rescan two minutes after the release. The
  catalog shows the newest report that was finished when it was built,
  and each page shows the time of its scan.

  The report is a claim of the scheduled job and carries no attestation.
  An exploit of Trivy's image parsing in that job can change the counts
  and grades the site shows as text, and nothing else.

  With `CATALOG_OFFLINE=1` the build reads the report from
  `$CATALOG_SECURITY`.

  - Test: `catalog/test_catalog.py` (`Security.test_build_reads_the_newest_report`, `Site.test_pages_without_image_report_say_not_scanned`)
  - Since: #417

- CAT-39d: `/security/` MUST link every report of CAT-39b with its grade,
  and the footer of every page MUST link `/security/`.

  The operator reported on 2026-11-29 that none of the 62 report pages
  was indexed. Each was linked only from its generator or recipe page.
  The footer link reaches every report in two clicks from any page. The
  site navigation stays as CAT-63 decided.

  The largest report, paperless-ngx with 10,607 findings, was 1,135,193
  bytes on 2026-11-29, and 55,390 bytes after `gzip -9` (own measurement
  of the downloaded page; what GitHub Pages sends was not measured).
  Leaving out the optional end tags `</td>` and `</tr>` would make it
  817,033 and 53,633 bytes with the same DOM of 10,607 table rows, so the
  report keeps its markup. A smaller DOM needs fewer rows, for
  example one per advisory with its packages, which changes CAT-39b.

  - Test: `catalog/test_catalog.py` (`Security.test_overview`);
    `catalog/seo_check.py` (CAT-11r: every report is linked)
  - Since: #735

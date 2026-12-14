# Kapitan generator marketplace: Catalog, Generators and compatibility

Status: Approved
Code: `catalog/`, `docs/consumers.md` (CAT-34d, CAT-34e)
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the card and the page of a generator, its versions, and which version fits which upstream release.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-page-types.md](catalog-page-types.md) CAT-9 and CAT-9f (wrapping)
- [catalog-overviews.md](catalog-overviews.md) CAT-39 (the image report on the page)

## Cards and search

- CAT-8: Selecting several tags MUST show the generators that carry all of
  them, and the selection MUST be kept in the URL as `?tags=<a>,<b>`.

  Tags are multiply assigned (a generator can be `helm`, `operators` and
  `kubernetes` at once), so OR would widen the result with every click.
  The result line names the selected tags. Without
  JavaScript `/generators/` lists every generator.

  - Test: `catalog/test_catalog.py` (partial: the links and the markup; the
    filter itself runs in the browser)
  - Since: #45

- CAT-8a: Every tag shown on a card, a generator page or the tag overview
  MUST link to that tag's page `/tags/<tag>/`.

  Until this change the links went to the filtered home page. Audit tools
  flag internal links with query parameters, and the tag page (CAT-18)
  lists the same generators with the tag's definition; the filter chips
  on `/generators/` still combine tags.

  - Test: `catalog/test_catalog.py`
  - Since: #221

- CAT-10: `/generators/` MUST let visitors sort the cards by name, by the
  time of the latest version and by popularity score (CAT-23).

  Sorting by stars or 👍 alone was replaced by the score, which combines
  both with pulls; sorting by maintainer was considered and left out while
  every generator has the same one.

  - Test: `catalog/test_catalog.py` (partial: the sort keys in the markup)
  - Since: #45; at `/generators/`: #710

- CAT-14: The card MUST show the date of the latest version's scan record
  and the version page the full record with a link to the release run;
  the page MUST offer the version's SBOM for download, taken from its
  verified attestation.

  The catalog job runs `gh attestation verify` with the SBOM predicate
  type for each listed version and writes the predicate to
  `/generators/<name>/<version>.spdx.json`. A version without a record or
  SBOM says so. The page names what the checks cover, as listed checks
  that ran and passed, and links to what a listing covers; it shows no
  score or "secure" badge. The grade of CAT-39 rates the third-party
  images a version names, not these checks.

  In the rehearsal the fork's catalog showed the record and served
  `generators/keda/1.0.0.spdx.json`.

  - Test: `catalog/test_catalog.py`; manual: fork rehearsal (2026-10-11)
  - Since: #47

- CAT-22: Every card MUST show the same fields in the same order: its
  cube, the name as the only card-wide link with the owners' logins under
  it, the latest version as a pill beside them, the description clamped
  to three lines, the tags, "Built for" with one chip per software and
  version (or "Built for: not recorded"), and a foot with the date of the
  latest version, the scan date (or "Not scanned") and the popularity
  score of CAT-23, linked to its explanation.

  Users read the top left first and scan the first words of lines (NN/g);
  attributes that appear on some cards and not on others make a catalog
  look smaller and are hard to compare (Baymard), so missing values are
  stated instead of omitted. License and the note that stars are shared
  by several generators move to the generator page, where there is room
  to explain them. The version stands at the end of the card's head, in
  the same place on every card whatever the length of the name. Each fact
  in the foot carries its label. A generator built for several products,
  such as cert-manager with trust-manager, gets a chip for each, and a
  chip wraps as a whole. The cube is teal where the tags name Terraform
  and indigo otherwise, the colours of the start page's cargo. The name
  link stretches over the card and the tag and popularity links sit above
  it, the block-link pattern recommended by Heydon Pickering and Adrian
  Roselli; the focus ring is drawn when the name link has keyboard focus,
  not when a tag link does.

  - Test: `catalog/test_catalog.py`
  - Since: #73, #81, #92, #230; the Harbour card: #710

- CAT-26: A generator without a listed version MUST NOT have a card on
  `/generators/` or a tag page.

  Every version of a removed entry is yanked with the reason `entry
  removed`, and the index keeps them. Their card read "no listed version,
  all yanked" and looked like a second generator next to the one it was
  merged into, as calico-resources did beside calico. The generator page
  stays at its URL (CAT-5) and shows the reasons; the popularity page
  keeps its row, which that page links to.

  - Test: `catalog/test_catalog.py`
  - Since: #224; `/generators/`: #710

- CAT-26a: A generator without a listed version MUST NOT be counted on
  `/generators/`, a tag page or the start page (CAT-67).

  - Test: `catalog/test_catalog.py` (the counts of the tag filter and of
    the tag pages; the start page's count in `Site.test_start_page` of
    the implementation)
  - Since: #224; `/generators/` and the start page: #710

- CAT-23: Every generator MUST have a popularity score
  `round(10·log2(1 + 👍) + 4·log2(1 + stars ÷ n) + 2·log2(1 + pulls))`,
  shown on its card and page and explained at `/popularity/` with the
  inputs of every generator.

  👍 is the count on the generator's discussion (CAT-20), stars are the
  source repository's stars divided by the n listed generators that share
  the repository, pulls the "Total downloads" of the generator's package.
  The logarithm keeps one source from dominating and makes inflating a
  count by automation or bought stars pay off less and less; the weights
  follow how specific a signal is to one generator: a 👍 is given to this
  generator on purpose, stars are given to a repository and can be bought
  (arXiv:2412.13459), pulls include automation.

  GHCR has no download API: the REST package objects have no download
  field and the GraphQL package statistics do not cover the Container
  registry. The catalog job therefore reads the number from the public
  package page; when the page cannot be read, pulls count as 0 and the page
  says so. Every manifest fetch counts (measured: one `oras manifest
  fetch` raised the count by one), and the catalog job fetched each latest
  artifact on every build. The site therefore publishes its view model as
  `/catalog.json`, and the next build takes README, log index and SBOM of
  every unchanged digest from it and from the published SBOM files, so the
  job pulls each version once. A cache (`actions/cache`) would do the same
  but is forbidden by GI-10.

  - Test: `catalog/test_catalog.py`
  - Since: #83

- CAT-23a: The catalog job MUST work on up to eight versions at the same
  time when it collects log indexes, output diffs and SBOMs, and MUST name
  every output diff and SBOM it reads from an attestation in its log.

  Reading one attestation takes about 4 seconds. On 2026-12-14 GitHub Pages
  served 62 SBOMs and 17 output diffs of a complete deployment as empty
  files with status 200. The job read them again one after the other and
  without a message, and two releases ran into its limit of 10 minutes.

  - Test: `Site.test_build_reads_versions_in_parallel`
  - Since: this change

- CAT-15: The card and the version page MUST show what a version is built
  for, from the software and versions of the schemas QA-7 and QA-8
  validated its output against, marked as schema-checked.

  The release's compile gate records the result in `meta.json` as
  `compatibility`, like the krab result, so only versions published after
  this requirement carry it.

  Each software and version is shown once. Several schema groups of one
  release, such as linkerd.io and policy.linkerd.io, record the same
  software and version with different sources; the first source is linked.

  - Test: `catalog/test_catalog.py`
  - Since: #50, #132

## Generator page

- CAT-7: The generator page MUST show the README of the latest version that
  is not yanked, read from that version's published artifact by digest, as
  Markdown without raw HTML. The README MUST NOT be able to call a
  shortcode.

  Hugo expands shortcodes in text passed to `RenderString`, and an unknown
  one fails the whole build, so one README could block every deploy. The
  delimiters `{{<` and `{{%` are escaped before rendering, as for the
  CHANGELOG sections of CAT-36b. In prose they show as typed; in code the
  escaping backslash shows (`{{\<`), since Markdown keeps backslashes there.

  The README passed the gate and the review with the rest of the tree;
  the catalog job pulls the layer by digest, so it shows exactly what
  consumers fetch. Raw HTML is omitted and links with a script or data
  scheme are dropped. Images are not loaded, since the CSP allows only
  the site's own origin; each becomes a link to its target. Relative links
  and images point into the source tree at `source.sha`. A README above
  256 KiB is not shown.

  - Test: `catalog/test_catalog.py`
  - Since: #45, #293

- CAT-27: Each listed version on the generator page MUST show its output
  diff summary (PUB-9) against `output_diff.base` and the diff text from
  its verified attestation, at most 150 lines inline, and MUST offer the
  attested diff for download at `/generators/<name>/<version>.output.diff`.

  The catalog job verifies the attestation with `gh attestation verify`
  and the predicate type `https://kadet-hub.org/output-diff/v1`, as it
  does the SBOM (CAT-14), and keeps the text only when its sha256 equals
  the record's. A file the previous build published is reused when its
  sha256 matches, so each attestation is read once (CAT-23).

  The text goes into `<pre><code>` through Hugo's escaping, never through
  `safeHTML` or Markdown, with control characters removed (Unicode Cc
  other than tab and newline, and Bidi_Control). Its long lines follow
  CAT-9f from 48rem and CAT-9 below it.
  Beyond 150 lines the page says the text is truncated and links the
  download, which is the attested text unchanged.

  A version without a record was published before PUB-9 and says "No
  output diff recorded". A record with an error states the error; a
  record whose text does not verify says so.

  - Test: `catalog/test_catalog.py`; manual: fork rehearsal (pending)
  - Since: #226

- CAT-17: Every version on a generator page MUST have a permalink
  (`/generators/<name>/#v<version>`) that opens it, and MUST link the
  Sigstore transparency log entry of its provenance attestation.

  The catalog job reads the log index from the attestation it verifies
  with `gh attestation verify`, so a link only appears for a verified
  attestation. The entry lives in Sigstore's public, append-only Rekor
  log, independent of this site and of GitHub, so it stays checkable when
  a version is yanked or the catalog changes. The verify command is split
  into one flag per line.

  - Test: `catalog/test_catalog.py`
  - Since: #54

- CAT-19: A generator page MUST show its sections in one centered column
  of equal width, in the order README, Versions, and MUST have an "On this
  page" list linking each section that is present, which marks the section
  in view. Versions MUST show the newest listed version expanded, with its
  inventory entry, verify command, details and checks, and state once above
  the list how to consume a version (consumer workflow, terms, index
  serial, what the checks cover).

  Separate Install, Verify, Checks and Details panels for the newest
  version repeated what its expanded entry under Versions already shows.
  A side column made the panels different widths and pushed Checks and
  Details below the README on narrow screens. The list replaces it as the
  way to jump to a section; sections a generator does not have, such as
  the README for a fully yanked one, are left out of the list. On wide
  screens it sits beside the column and stays in view while scrolling, as
  on MDN and GitHub Docs, so the column keeps its width; on narrow screens
  it is a collapsed disclosure above the sections. Without JavaScript it is
  open and only the marking of the section in view is missing.

  - Test: `catalog/test_catalog.py`
  - Since: #56, #79, #111

- CAT-21: The generator page MUST link "Request a feature" to a new issue
  in the generator's source repository, prefilled with the generator's
  name in the title and its version and catalog page in the body.

  Owners implement features in their own repository and watch its
  tracker, not the registry's; the registry's report form (CAT-12) stays
  for problems with a listed version. Sources are on github.com or
  gitlab.com (`policy/entry.schema.json`), so there are two URL forms: `/issues/new?title=&body=`
  and `/-/issues/new?issue[title]=&issue[description]=`. The link is on
  the page, not the card, as in the catalogs compared (Raycast puts
  "Request Feature" on the extension page, none of ten catalogs on the
  card); the card keeps one click target and the tag links.

  Sources under the registry's GitHub owner open the issue form
  `feature-request.yml` instead (`template=` with the `generator` and
  `version` fields prefilled). The form is an organisation default in the
  owner's `.github` repository, so every generator repository there gets
  it, and the generator template ships a copy for repositories created
  from it. Other sources keep the prefilled body, because the registry
  cannot tell whether a foreign repository has the form.

  - Test: `catalog/test_catalog.py`
  - Since: #73, #93

- CAT-32: Every generator page MUST have a `badge.json` next to its
  `index.html` in the shields.io endpoint schema, with the label
  `kadet-hub` and, as message and colour, the latest listed version and
  `blue`, or `not listed` and `lightgrey` for a generator without a listed
  version. `sitemap.xml` MUST NOT list it.

  A badge in the README of the source repository tells its visitors that
  the generator is listed and in which version, and links the page with
  its checks. The endpoint form was chosen over an image the build renders:
  shields.io draws the badge from the JSON when the README is viewed, so it
  follows a new version or a yank with the next catalog build, without a
  commit in the author's repository, and the site keeps serving only static
  files. A generator whose versions are all yanked keeps its page (CAT-5,
  CAT-26), so a badge in a README keeps resolving and says it is no longer
  listed.

  The schema is the one documented at
  `https://shields.io/badges/endpoint-badge` (read on 2026-10-15):
  `schemaVersion` 1, `label` and `message` required, `color` a named
  colour, `lightgrey` by default. Hugo writes the file as the output
  format `badge` (`application/json`, plain text), enabled for
  `/generators/*` next to the Markdown variant (CAT-28). The sitemap names
  only the HTML URL of each page, as for the variants.

  - Test: `catalog/test_catalog.py`
  - Since: #246

- CAT-32a: The page of a generator with a listed version MUST show the
  Markdown `[![kadet-hub](https://img.shields.io/endpoint?url=<badge.json
  URL>)](<page URL>)` in a disclosure "Badge" below the page's actions, as
  a snippet with a copy button (CAT-9), and MUST NOT load the badge image.

  The CSP admits images only from the site's own origin (CAT-3, CAT-25); a
  preview would need `img-src https://img.shields.io` and would send every
  visitor's address to shields.io. The snippet is text in `<pre><code>`.
  A section "Badge" after Versions was tried first: it is too short to
  reach the part of the viewport where the "On this page" list marks a
  section (CAT-19), so the list never marked it, and authors are the only
  readers who need it. A generator without a listed version has no
  disclosure, since its badge reads "not listed". `docs/authors.md` shows
  the snippet.

  - Test: `catalog/test_catalog.py`
  - Since: #246

- CAT-80: Every generator page MUST have a section "Guides" that links
  each guide naming the generator in its front matter `generator_links`,
  and MUST NOT have the section when no guide does.

  An entry is the generator's name, or the name and the anchor of a
  heading in the guide, as in
  `cloudnative-pg#cloudnative-pg-topology-spread-constraints`. Such a link
  goes to the heading and carries its text, and an anchor without its
  heading fails the build. A guide links the generator page (CAT-11h), but
  the page's own text is the README from the artifact, so without the
  section there is no way back. The section follows "Used in stacks"
  (CAT-48), and the "On this page" list of CAT-19 links it before
  Versions. The Markdown variant (CAT-28) does not carry it.

  - Test: `catalog/test_catalog.py` (`Site.test_generator_page_links_its_guides`)
  - Since: #736

- CAT-82: Every generator page MUST have a section "Kinds" that links the
  kind page (CAT-29b) of each kind the generator renders, and MUST NOT
  have the section when none of its kinds has a page.

  A kind page lists the generators that render the kind. Until this change
  no generator page linked back, so each kind page had one link, from
  `/kinds/` (CAT-11w). The section follows "Guides" (CAT-80), and the "On
  this page" list of CAT-19 links it before Versions. The Markdown variant
  (CAT-28) does not carry it.

  - Test: `catalog/test_catalog.py`
    (`Site.test_kind_pages_for_kinds_two_generators_render`)
  - Since: #738

## Compatibility

- CAT-30: The site MUST have a page at `/compatibility/` with one row per
  listed generator (CAT-26) showing, for its latest listed version, the
  Kapitan range the manifest declares, the Kapitan version the release
  compiled it with, the inventory backends it compiled on, whether it
  compiled to the same output with `--cache`, the krab result and what it
  is built for (CAT-15). The details of every listed version on the
  generator page and the Markdown variant (CAT-28) MUST show the same facts.
  A fact the version does not record MUST read "not recorded".

  Before adopting a generator, people ask whether it works with their
  Kapitan version and inventory backend. The answers were spread over the
  manifest range, the scan record and the krab line of each version. The
  page states only what the release recorded for the artifact itself:
  "checked" means the release build compiled the fixture with that Kapitan
  version and backend. The declared range has its own column, because
  CMP-3 only requires it to include the pinned version; no other version in
  the range is compiled.

  The facts and their sources:

  - Kapitan declared: `kapitan`, the manifest's range (PUB-4).
  - Kapitan checked: the version in the tool of the scan record's `sandbox`
    check, which reads `gVisor <release>, Kapitan <version>` (PUB-7).
  - Backends checked: `backends` (PUB-11).
  - With --cache: "passed" when `backends` is recorded. CMP-5 runs on every
    backend, and a finding fails the build before the record is written.
  - krab: `krab` (CMP-4).
  - Built for (schema-checked): `compatibility` (CAT-15).

  Versions published before PUB-11 have no `backends` record, so their
  backends and `--cache` read "not recorded". On 2026-10-15 that held for
  all 35 listed latest versions; each had a scan record naming Kapitan
  0.36.3 and the krab result `compatible`. The gate commit in 27 of those scan
  records already ran CMP-5, but the record does not say on which backends
  (PUB-11 says why that is not derived).

  The three views take the facts from one partial, `_partials/compat.html`,
  which returns label, text and HTML of each fact; the table, the version
  details and the Markdown variant only lay them out, so all three show the
  same text. In the version details the facts replace the rows Built for,
  Kapitan and krab. A separate block for the newest version would repeat
  its expanded entry, which CAT-19 removed.

  The table takes the full page width, with fixed columns, so it wraps
  instead of scrolling (CAT-9). On screens narrower than 60rem each row is
  shown as a block with every value after its column name: seven columns
  in less width break words such as "compatible" in the middle. Columns
  sized by their content were tried; with `overflow-wrap: anywhere` the
  browser squeezed the short columns further. The site navigation and
  `/llms.txt` link the page; it has no Markdown variant.

  - Test: `catalog/test_catalog.py`
  - Since: #242

People choose a generator version by the upstream release they run: "I run
cert-manager 1.19, which certmanager version do I use?". The answer is in
each version's `compatibility` record (CAT-15), but finding it meant opening
every version and comparing records by hand. Artifact Hub added the app
version to its version list for the same request
([artifacthub/hub#4373](https://github.com/artifacthub/hub/issues/4373)).
The site therefore shows the record of every listed version in one table and
offers a selector over it; tools read the same records from `catalog.json`.

On the index of 2026-10-16 no generator had two listed versions built for
different versions of the same software. For most typed versions the honest
answer is therefore "none", and the selector says so instead of guessing
silently.

- CAT-34: Every generator page with a listed version MUST have, under
  Versions, a table of its listed versions with a column "Built for
  (schema-checked)" that names each software and version of the version's
  record, one per line, or "not recorded".

  The table is plain HTML, so without JavaScript it is the answer, read row
  by row. Each version links its permalink (CAT-17). Yanked versions are
  left out, since none of them can be picked; their entries stay in the
  list below.

  - Test: `catalog/test_catalog.py`
  - Since: #254

- CAT-34a: Above the table, the page MUST offer a selector "I run
  <software> <version>" that shows only the listed versions whose record
  names exactly that software and version.

  The software list holds every software a listed version's record names,
  once and sorted. A generator built for several products, such as
  cert-manager with trust-manager, is matched for one product at a time.
  The version is typed, with the recorded versions of the selected software
  as suggestions, because the version a visitor runs is often one that no
  generator version was built for. Typed and recorded versions compare as
  text after trimming whitespace and one leading `v` before a digit, so
  `v1.21.2` matches `1.21.2`.

  Kubernetes is listed only for generators whose records name it, which are
  those that ship core schemas. The kube-apiserver version QA-10 checks
  against is not recorded per version, so the selector cannot answer the
  Kubernetes question for other generators.

  The selector is progressive enhancement in `site.js`, which the CSP
  allows (`script-src 'self'`). Without JavaScript the form stays hidden and
  the table lists every listed version. The script reads software and
  version from data attributes and writes its result with `textContent`, so
  it builds no markup from data (CAT-3).

  - Test: `catalog/test_catalog.py` (partial: markup, options and data
    attributes; the matching runs in the browser); manual: browser run at
    375px and desktop width, light and dark (2026-10-16)
  - Since: #254

- CAT-34b: When no listed version is built for exactly the selected
  version, the selector MUST say "No listed version is built for <software>
  <version>" and show the listed versions built for the nearest newer
  recorded version of that software, labelled as not checked against the
  selected version.

  Nearest newer is a guess about upstream compatibility, not a check: the
  schemas of cert-manager 1.21.2 can accept output that a 1.19 operator
  ignores. The result is styled as a warning and names the version it was
  not checked against.

  Two versions compare by their dot-separated numbers when both are digits
  and dots after the leading `v` is removed; a missing part counts as 0, so
  1.21.2 is newer than 1.21. A recorded version such as Linkerd's
  `edge-26.6.3` or Thanos's `main@1b6edfb` only matches exactly and is
  never the nearest newer one. When no recorded version is newer, or the
  typed version is not digits and dots, the selector says so and shows no
  version.

  - Test: manual: browser run (2026-10-16)
  - Since: #254

- CAT-34c: `/compatibility/` MUST have the same table and selector over
  every listed version of every listed generator (CAT-26).

  The table follows the CAT-30 table under its own `h2`, with one row per
  listed version, named `<generator> <version>` and linked to its
  permalink, by generator name and newest version first. CAT-34a and
  CAT-34b apply to all rows at once: the nearest newer version is the
  nearest one any generator records, so a generator whose records name only
  older versions shows nothing there. Its own page answers for it alone.

  - Test: `catalog/test_catalog.py` (partial: as CAT-34a); manual: browser
    run (2026-10-16)
  - Since: #254

- CAT-34d: `docs/consumers.md` MUST document the fields of `catalog.json`
  that hold what a version is built for, with a jq example and a Renovate
  custom datasource recipe that filter them, and MUST state that
  `catalog.json` is unsigned and that the consumer workflow still verifies
  the digest (CON-2).

  Agents and Renovate need the lookup without parsing a page. The fields are
  `generators[].versions[]` with `version`, `digest`, `yanked` and
  `compatibility[]` (`software`, `version`, `source`). The signed
  `index.json` carries the same records, since `release/index.py` copies
  every `meta.json` key, but reading it takes an OCI fetch and an
  attestation check that a Renovate custom datasource cannot do.

  `catalog.json` is the site's view model (CAT-23), served by GitHub Pages
  without a signature. It is acceptable input because Renovate only
  proposes: the consumer workflow checks the digest against the attested
  index and fails a pull request whose digest is not listed or is yanked.
  The recipe returns `releases[].digest`, which Renovate's custom datasource
  hands on as the new digest for the regex manager's `currentDigest`, and
  disables the preset's docker lookup for that generator, so the two do not
  propose competing updates.

  A test runs the documented jq example against the fixture build's
  `catalog.json` and parses the recipe, so `catalog-tests`, which also runs
  on changes to `docs/consumers.md`, fails when either drifts from the
  fields.

  - Test: `catalog/test_catalog.py`; manual: Renovate dry run of the recipe
    against the live `catalog.json` (2026-10-16)
  - Since: #254

- CAT-34e: `docs/consumers.md` MUST document the `kinds` and `sections`
  fields of `catalog.json` with a jq example that looks up the generators
  rendering a kind, and MUST state that the keys of `kinds` are the
  sections of CAT-29, not API groups.

  A tool that reads `kinds` as keyed by API group finds a key `v1alpha1`,
  which is no group. It is the section of Talos machine config, whose
  apiVersion `v1alpha1` has no group (CAT-29, CAT-29b). The doc names the
  rule: the API group, `core` for `v1` without a group, the version for
  any other apiVersion without a group. Below a section, kinds are keyed
  in lower case, and each entry holds `name`, `rendered`, `schema`,
  `versions` (apiVersion to generators) and `page`. `sections` splits the
  section names into `builtin` and `custom` (CAT-29c).

  A test runs this jq example against a fixture build with a core
  `ConfigMap` and a Talos `v1alpha1` `ConfigMap` and expects one line per
  section.

  - Test: `catalog/test_catalog.py`
  - Since: #335

Related: CAT-15, CAT-30, CON-2.

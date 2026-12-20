# Kapitan generator marketplace: Catalog, Site, build and data

Status: Approved
Code: `catalog/`, `policy/tags.yaml`, `README.md`, `docs/consumers.md`, `.github/ISSUE_TEMPLATE/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: how the site is built from the index and deployed, its URLs, its CSP,
the page counter, tags and glossary, `llms.txt` and the Markdown variants, and the links of the footer.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-titles.md](catalog-titles.md) CAT-11 (title and description)

## Catalog

The catalog at `https://kadet-hub.org` lets people find a generator and
copy a pinned inventory entry. It is a view on the index: the release
workflow generates it with Hugo from the `index.json` the index job just
published or verified unchanged, and deploys it with GitHub Pages from
`kadet-hub/registry`. The site has no backend, no accounts and no data of
its own, so a later platform with ratings can read the same index instead
of migrating site data.

Each generator has a card (CAT-22) and a page at `/generators/<name>/`
with the latest version's README and every version. The cards are listed
at `/generators/` (CAT-67a), and `/` is a start page (CAT-67). Search and tag filter run in the browser over the rendered cards.
Owner logins and stars come from the GitHub API at build time; they are
display data only, and a failed lookup shows the user ID or no stars.

A generator has no logo of its own: its card and its page show a cube,
teal where its tags name Terraform and indigo otherwise, the colours of
the start page's cargo (CAT-22). Submitters supply no images, so none needs to be checked. The
icons are Lucide's (ISC), inlined into every page as an SVG sprite. The
site follows the system colour scheme; a toggle overrides it and is
remembered in the browser's `localStorage`.

- CAT-1: The release workflow MUST build the catalog from the index it
  published or verified in the same run, and deploy it from a job bound to
  the `github-pages` environment, which admits only `main`.

  Run on 2026-10-09 in the rehearsal fork: one release run published the
  artifact and the index and deployed the catalog under a project path;
  the version page showed the attested digest and the owner's login.

  A failed Hugo build MUST print Hugo's error. `catalog/build` runs Hugo
  with `--logLevel error` and discards its statistics on stdout; with
  `--quiet`, Hugo 0.167 printed nothing and the job only exited 1.

  - Test: manual: fork rehearsal (2026-10-09); `catalog/test_catalog.py` (`test_recipe_file_missing_fails_the_build`, the error text)
  - Since: #16, #295

- CAT-2: A version page MUST show the inventory entry with version and
  digest, `source: ghcr.io/kadet-hub/<name>:<version>@sha256:<digest>`, and
  the CON-2 verification commands; a yanked version MUST show its reason and
  no inventory entry.
  - Test: `catalog/test_catalog.py`
  - Since: #16, #234

- CAT-3: Every HTML page MUST render every value from the index and the
  GitHub API through Hugo's contextual escaping and MUST NOT load scripts,
  styles or fonts from another origin.

  Description, tags, owners and the output diff text (CAT-27) come from
  submitters; a description or diff with markup is shown as text.
  `/llms.txt` (CAT-16) and the Markdown variants (CAT-28) are plain text,
  written without HTML escaping.

  - Test: `catalog/test_catalog.py`
  - Since: #16, #226, #231

- CAT-3a: The CSP MUST allow `connect-src 'self'`.

  Lighthouse fetches `/robots.txt` from inside the page. Under
  `default-src 'none'` with no `'self'` in `connect-src` that fetch is
  blocked, and Lighthouse fails its robots.txt audit with "Lighthouse was
  unable to download a robots.txt file". That cost 8 points of the SEO
  score, 0.92 instead of 1, and audit tools built on Lighthouse report it
  as an invalid robots.txt. Crawlers fetch the file directly and were
  never affected. The site's own scripts make no requests, so `'self'`
  opens nothing they use.

  - Test: `catalog/test_catalog.py`; manual: Lighthouse SEO category on a local build
  - Since: #321

- CAT-5: URLs `/`, `/generators/` and `/generators/<name>/` MUST stay
  stable.
  - Test: none
  - Since: #16; `/generators/`: #710

- CAT-6: `/` MUST link to `docs/consumers.md` and `docs/authors.md`.

  `docs/authors.md` describes registration for authors: manifest, fixture
  project, entry and what the gate and the review check, and when a
  generator is worth writing and when another Kapitan input is the better
  tool, with ideas for generators, and how to patch a Helm chart instead of
  wrapping it in a generator (DEC-15). The root `README.md` points to the
  catalog and both documents, and the template repository
  `kadet-hub/generator-template` starts a generator with the files the gate
  expects, a local check and `AGENTS.md` for coding agents.

  On `/` the links are "Use a generator" and "Publish a generator" under
  the navigation's "More" (CAT-63), since the start page's hero has no
  buttons (CAT-67).

  - Test: `catalog/test_catalog.py` (`test_home_links_both_guides`)
  - Since: #18, #158

- CAT-6a: `/generators/` MUST say so when no generator is listed.

  The start page shows no catalog, so the empty state moves with the
  cards (CAT-67a) and links `docs/authors.md` to add the first one.

  - Test: `catalog/test_catalog.py` (`test_empty_index_says_so`, which
    reads `/generators/` once the catalog moves there)
  - Since: #18, #158 on `/`; at `/generators/`: #710

- CAT-4: `tags` in the manifest MUST come from the enum in
  `policy/manifest.schema.json`: `kubernetes`, `helm`, `operators`,
  `terraform`, `cloud`, `observability`, `security`, `networking`,
  `database`, `ci`, `clusters`, at most five per manifest.
  - Test: `gate/test_check_entry.py` (`Manifest`)
  - Since: #16, #133

- CAT-13: `policy/tags.yaml` MUST define every tag of the enum, with its
  meaning and when to assign it and when not; the site MUST render it at
  `/tags/`, linked from the tag filter, and MUST have a glossary at
  `/glossary/` that links to the Kapitan documentation.

  The file is the reference for review: a tag is a claim by the
  submitter, and the reviewer checks it against this text. The
  `evidence` field names what the gate verifies for `kubernetes`,
  `helm` and `terraform` (QA-6).
  Each tag button shows how many listed generators carry the tag, as
  `security (6)`, and is disabled when the current selection would leave
  none.

  - Test: `catalog/test_catalog.py`
  - Since: #45

- CAT-13a: Every glossary entry MUST have a lowercase, hyphenated `id`
  that is unique on the page and stays stable once published, and the
  glossary MUST carry schema.org `DefinedTermSet` JSON-LD with one
  `DefinedTerm` per entry. Every entry MUST be linked from at least one
  other page of the site.

  The glossary defines Kapitan and its concepts first (inventory, class,
  target, interpolation, inventory backend, ref, kadet, dependency), then
  kadet-hub's own (generator, fixture, recipe, proof level, fetch
  inventory, kind, custom resource and CRD, operator, gate, sandbox,
  server-side dry run, output capability, output diff, krab, consumer
  workflow), then the supply chain (OCI artifact, digest, SBOM,
  provenance, attestation, index, yanked). A Kapitan concept links its
  page in the Kapitan documentation, a Kubernetes concept its page in the
  Kubernetes documentation. Entries live in the front
  matter of `content/glossary.md`, so the list and the JSON-LD come from
  the same text; each `DefinedTerm` has the entry's name, its definition
  as plain text and its URL with the anchor.

  Guides, recipe pages and posts link the first use of a term in body
  text to `/glossary/#<id>`, not in headings, code or existing link
  text, and only where the word has the glossary's meaning: "kind" in
  "kind cluster" is the tool, not a Kubernetes kind. The glossary's title
  and description follow CAT-11 and CAT-11a and name Kapitan with
  Kubernetes. Both name Kapitan terms the glossary defines, so that a
  searcher who typed one sees it in the result. Which terms they name is
  a choice, not measured search volume.

  Related: CAT-11, CAT-11a, CAT-37.

  - Test: `catalog/test_catalog.py` (`test_glossary`)
  - Since: #286; fixture, proof level, operator and the recipe entry for
    kadet-hub/recipes: #371; inventory backend, dependency, fetch
    inventory, sandbox and consumer workflow: #687; Kapitan terms in the
    title: #725

## Page counter

- CAT-25: When `params.goatcounter` in `catalog/site/hugo.toml` names the
  origin of a GoatCounter instance, every page MUST count its view with
  `count.js` served from the site's own origin, and the CSP MUST allow that
  origin in `connect-src` and `img-src` and no other origin besides its
  own. Without the parameter the site MUST load no counter and the privacy
  page MUST say it runs no analytics.

  GoatCounter counts without cookies. kadet-hub runs its own instance,
  `https://stats.kadet-hub.org`, on a server at netcup, so page views
  reach no third party; the hosted
  goatcounter.com service would need an account there and was set aside
  for that reason. The hosted `count.js` would need
  `script-src https://gc.zgo.at` and break CAT-3, so the site ships a copy
  of it, which receives no updates by itself: `static/count.js` is
  `https://gc.zgo.at/count.js` byte for byte, with its ISC license under
  `static/licenses/`. The script sends the path, title, referrer and
  screen width with `navigator.sendBeacon`, or an image request where
  that fails, and reads `skipgc` from `localStorage` to skip the
  operator's own visits. The privacy page names the instance and what it
  receives. Cloudflare Web Analytics was considered; its beacon script is
  only served from `static.cloudflareinsights.com`.

  - Test: `catalog/test_catalog.py`
  - Since: #196

- CAT-25a: A request to the counter MUST NOT carry the query of a page's
  URL, neither as the page counted nor as its referrer.

  `count.js` sends `location.search` as the parameter `q` of every count
  and event, whatever its `path` setting says (`get_data` in the shipped
  copy), while the privacy page names only path, title, referrer and
  screen width. A search from the start page lands on
  `/generators/?q=…` (CAT-67b), so the typed query would reach the
  GoatCounter instance, as the recipe finder's `/recipes/?q=` (CAT-37i)
  and the tag filter's `?tags=` already let it today. The pages with such
  a query set `no_onload` in `data-goatcounter-settings`, and `site.js`
  counts the view itself at a moment the URL holds no query: it replaces
  the URL by its path, counts, and puts the query back. `count.js` stays
  the upstream copy (CAT-25).

  The query also travels as the next page's referrer. `count.js` sends
  `document.referrer` as `r` when no referrer is set, and within one
  site the browsers' default policy, `strict-origin-when-cross-origin`,
  hands on origin, path and query
  ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy),
  read 2026-11-22). A card followed from `/generators/?q=helm` would
  send `helm` with the generator page's count. Every page therefore
  carries `<meta name="referrer" content="strict-origin">`, and a link
  within the site hands on the origin alone. In Chrome 156 on
  2026-11-22, `document.referrer` after such a link held the full URL
  without the meta element and the origin with it. To other sites over HTTPS
  the policy sends the origin, as the default does. GoatCounter loses the
  path of a referrer inside the site, which nothing reads; the referrers
  per network that CAT-36a compares come from other sites. The policy
  sits in a meta element because the site cannot set response headers on
  GitHub Pages, as for the CSP. A `referrer` callback in `site.js` would
  keep the internal paths, but it would have to run before `count.js` on
  every page.

  - Test: `catalog/test_catalog.py` (`Site.test_counter_sees_no_query`:
    the referrer meta element on every HTML page of the fixture build,
    `no_onload` on `/generators/` and `/recipes/`, and the count in
    `site.js` with the query removed); `catalog/browser.mjs` through
    `InChrome.test_rendered_pages`: it opens `/generators/?q=httproute`
    on the fixture build, which finds the fixture's `demo`, follows the
    card to its generator page, and finds `httproute` in no request to
    the counter
  - Since: #711

- CAT-42: Copying a fetch inventory or a verify command, and following
  the link to a generator's source repository or to a recipe's folder in
  kadet-hub/recipes, MUST count as a GoatCounter event. The event's name
  MUST be the action, `copy-fetch-inventory`, `copy-verify` or
  `source-repo`, a `/`, and the page, `generators/<name>`,
  `recipes/<name>` or `quickstart`. The privacy page MUST name the
  events.

  Page views show which pages are read, not whether a reader went on to
  use a generator or recipe. These three actions are the closest the
  static site gets to that. The elements carry `data-goatcounter-click`,
  which the shipped `count.js` binds on load (`bind_events`), so the site
  needs no script of its own. An event goes to the same endpoint as a page
  view, with `navigator.sendBeacon` or an image, so the CSP of CAT-25
  stays as it is.

  GoatCounter takes the event's name as its path, which must not start
  with `/`, and sends no referrer with an event, so the name carries the
  page. A copy button sets `data-goatcounter-title` to its label, because
  GoatCounter otherwise sends the element's HTML, the icon's SVG. A click
  on a copy button counts also when the browser refuses the copy. Without
  `params.goatcounter` no counter loads and the attributes do nothing.

  - Test: `catalog/test_catalog.py` (`Site.test_conversion_events`,
    `Quickstart.test_commands`)
  - Since: #540

## Machine-readable pages

- CAT-16: The site MUST publish `/llms.txt` in the llmstxt.org format, naming
  the marketplace's purpose and linking the author guide, the template and
  its `AGENTS.md`, the tags, the kinds (CAT-29), the compatibility page
  (CAT-30), the wanted page (CAT-31), the statistics page (CAT-33), the
  glossary, the gate's policy files,
  and the Markdown variant (CAT-28) of every generator with a listed version
  and of every guide.

  Coding agents asked to write a generator start there instead of guessing
  the gate's rules from the HTML; agents asked to use one find it in the
  list and read its Markdown variant instead of the page.

  The template `layouts/home.llms.txt` writes the file at build time as an
  output format of the home page; until this change it was a static file
  and named no generator. The fixed sections are written out in the
  template. The section "Generators" has one line `- [<name>](<index.md
  URL>): <description>` per generator and follows CAT-26; the section
  "Guides" has one line per guide with its description. "Optional" stays
  last, the proposal's convention for links an agent can skip. The
  proposal does not define `llms-full.txt`, and the site publishes none.
  The file links `/kinds/` (CAT-29), which names every kind with its
  generators, and no kind page, since those have no Markdown variant.

  The description comes from the submitter and is written as text on one
  line: whitespace runs become one space and the control characters of
  CAT-27 are removed. Markup in it is kept as typed.

  - Test: `catalog/test_catalog.py`
  - Since: #51, #231, #235, #242, #245, #251

- CAT-28: Every generator page and every guide MUST have a Markdown variant
  at `index.md` next to its `index.html`, and `sitemap.xml` MUST NOT list
  the variants.

  The llmstxt.org proposal puts a page's Markdown at the page's URL with
  `.md` appended, and at `index.html.md` or `index.md` for a URL without a
  file name. Hugo's built-in `markdown` output format (`text/markdown`,
  base name `index`, plain text) is enabled for `/generators/*` and
  `/guides/*` by a cascade in `hugo.toml`. The sitemap names the canonical
  HTML URL of each page, and `catalog/seo_check.py` (CAT-11d) reads only
  `.html` files, so neither sees the variants. GitHub Pages serves `.md` as
  `text/markdown`, which browsers do not render (checked on llmstxt.org, a
  GitHub Pages site, on 2026-10-15).

  The variant of a generator with a listed version has the name, the
  description as in CAT-16, the latest version and its date, its
  compatibility facts (CAT-30), owners, tags, the page's URL, the inventory
  entry and verify command of that version, and its README. Entry and command come
  from the partial the page uses, `_partials/commands.html`, so both show
  the same text. The README is the Markdown of `catalog.json` as the
  artifact carries it, not the filtered HTML of CAT-7: raw HTML and links
  with any scheme and shortcode delimiters stay in as typed, and a line
  names the base relative links resolve against. The variant of a generator without a listed version has
  the name, each version with its yank reason and the page's URL. A guide's
  variant is its title and its Markdown source with its shortcodes
  rendered; the diagrams of CAT-35a render as nothing there.

  - Test: `catalog/test_catalog.py`
  - Since: #231, #242, #257, #293

## Feedback, footer and README

- CAT-12: The generator page MUST link to an issue form for reporting a
  problem with that generator, prefilled with its name and latest version,
  and the home page MUST link to an issue form for requesting a new
  generator.

  The forms are GitHub issue forms in `.github/ISSUE_TEMPLATE`; the site
  has no backend, so a visitor needs a GitHub account. The report form
  sends malicious behaviour and vulnerabilities to private vulnerability
  reporting (SECURITY.md) instead of a public issue. The request form
  asks what the generator should render and for the upstream sources it
  would wrap: Helm chart, Kustomize base, manifests or CRDs, Dockerfile,
  Terraform module.

  - Test: `catalog/test_catalog.py` (the links); `tests/workflow-policy`
    does not cover the forms
  - Since: #45

- CAT-20: Each listed generator MUST have one discussion in the
  "Generators" category of the registry's GitHub Discussions, and its card
  and page MUST show the discussion's 👍 count and link it.

  Stars belong to a repository, and one repository can hold several
  generators, so they say nothing about a single generator. A 👍 on the
  generator's discussion does, needs only a GitHub account and no backend
  here. The catalog job opens a missing discussion, titled with the
  generator's name, with `discussions: write`, and reads the counts at
  build time like the stars. It never opens a second discussion for a title
  that exists in the category, and counts only the discussion the workflow
  opened, so a discussion someone else opened under that title is not
  counted. The opening post asks for a 👍, links the generator page and
  sends bug and security reports to the report form (CAT-12), so they
  reach the owners instead of a comment thread. Without the category the
  catalog shows no counts and the job warns. The release workflow also runs daily, so counts are at most a day
  old.

  Where several listed generators share a source repository, the stars
  MUST be labelled as repository stars with the number of generators that
  share them.

  - Test: `catalog/test_catalog.py`
  - Since: #57

The footer names the index serial the site was built from, and the
generator page's Versions section explains it: consumers set `index_serial`
in `.kapitan-sandbox.yaml` to the serial they last checked, so an older
index is refused (CON-2).

- CAT-57: The footer of every page MUST link the repository
  `https://github.com/<owner>/registry`.

- CAT-57a: Every post page MUST link the repository
  `https://github.com/<owner>/registry` in a line of its own after the
  share links.

  The footer linked only files inside the repository, and the post's own
  links lead to its discussions and its source file. The navigation's
  "GitHub" link sits under "More" (CAT-63).
  A reader who finishes a post or reaches the footer gets a direct link
  to the repository's front page, which holds the README, the site, the
  gate and the posts. The links carry no `rel="nofollow"`. CAT-36c sets
  it on compose forms behind a login and CAT-36b on text from generator
  authors, and this repository is the site's own.

  Related: CAT-36a.

  - Test: `catalog/test_catalog.py` (`Site.test_legal_pages_and_notices`
    for CAT-57, `Site.test_blog_post_page` for CAT-57a)
  - Since: #682

- CAT-56: `README.md` MUST link the playground at
  `https://kadet-hub.org/playground/` above its first `##` heading.

  GitHub shows the README as the repository's front page. It said what
  the registry is and linked the documents, but had no example and no way
  to see compiled output without installing Kapitan. The playground
  compiles in the browser ([playground.md](playground.md)), so it is the
  shortest path from the README to output. Below the link, the README
  says what a generator and a recipe are and how they map to a Helm chart.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_readme`)
  - Since: #682

- CAT-56a: The quickstart in `README.md` MUST use the install command and
  the compile commands of `/quickstart/` (CAT-40) and MUST NOT pin a
  recipe version.

  The quickstart compiles the uptime-kuma recipe without a cluster, for a
  reader who knows Kapitan, and links `/quickstart/` for the way to a
  running app. The reader saves the fetch inventory from the recipe page,
  whose build writes the latest version and digest (CAT-38). Nothing
  updates a pin in the README, so one written there would go stale with
  the recipe's next release. The test compares the install command with
  the quickstart page, which `Quickstart.test_commands` compares with
  `docs/consumers.md`.

  Run on 2026-11-12 in a shell with an empty home directory and an empty
  uv cache, with the fetch inventory of uptime-kuma 1.0.1 from its recipe
  page: the install, the project files and both compile commands took 22
  seconds. The first compile command exited with status 1 as the README
  says, and the second wrote a StatefulSet and a Service under
  `compiled/uptime-kuma/manifests/`.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_readme`, partial:
    the target, which comes from the recipe's README in kadet-hub/recipes);
    manual: the run above
  - Since: #682

- CAT-56b: Every row of the Helm comparison in `README.md` MUST link a
  guide of the site that backs it.

  A comparison on the front page is read as a claim about Helm. The
  guides measured each difference on real charts or a script, so a reader
  can check the row there.

  - Test: `catalog/test_catalog.py` (`Quickstart.test_readme`, partial:
    the guide exists; whether it backs the row is a review question)
  - Since: #682

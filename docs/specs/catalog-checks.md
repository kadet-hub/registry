# Kapitan generator marketplace: Catalog, Dates and checks of the built site

Status: Approved
Code: `catalog/seo_check.py`, `catalog/lastmod_check.py`, `catalog/site/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the dates of a page, and what every built page must pass: links, sitemap, structured data, headings, loaded files.

Rules from other files that apply:
- [catalog-titles.md](catalog-titles.md) CAT-11 and CAT-11g (titles, and which pages carry `lastmod`)

## Dates

- CAT-83: The sitemap's `lastmod` of a page MUST be the time its content
  last changed, taken from the sources in this table, and MUST be left
  out where the table names none. A build MUST NOT set it from its own
  time, and two builds from the same sources MUST write the same sitemap.
  The sitemap MUST NOT carry `changefreq`.

  | Page | `lastmod` is the newest of |
  |---|---|
  | guide, post, quickstart, `/try/`, `/about/`, `/glossary/`, `/imprint/`, `/privacy/` | its front matter `lastmod`, else `date` |
  | release post (CAT-36b) | its date, the Monday after its week |
  | generator page | the `published` time of each version in the index, yanked ones included; the yank date (below) when a version is yanked or has an advisory |
  | recipe page | its front matter `lastmod`; for a recipe in the index also what a generator page counts, and the yank date of each yanked generator a version pins |
  | `/generators/`, `/compatibility/`, `/kinds/` | every generator page |
  | kind page | the generator pages of every generator that had the kind in a listed version |
  | tag page | the generator pages of every generator that had the tag in a version; the commit of `policy/tags.yaml` |
  | `/tags/` | the commit of `policy/tags.yaml` |
  | `/recipes/`, `/guides/`, `/blog/`, `/stacks/` | the recipe pages, the guides, the posts, the stack posts |
  | `/`, `/security/` and each report, `/popularity/`, `/stats/`, `/wanted/`, `/playground/` | none |

  Content here means what an author or a maintainer changed: a published
  version, a yank, an advisory or the text of a page. README, CHANGELOG,
  output diff, description, tags and kinds of a version are fixed by its
  digest, so they change only with a new version or a yank. Stars, pulls,
  👍, popularity scores, image scans, discussion links, requests, template
  and style changes are not counted. The pages without a date show mostly
  such data, which changes daily and has no recorded change time. The
  start page shows counts, a recorded compile and links, none of which
  carries a date of its own; until #745 Hugo gave it the newest
  date of any page.

  The index records no time for a yank or an advisory. The yank date is
  therefore the committer date of the last commit on `main` that changed
  the entry file, `generators/<name>.yaml` or `recipes/<name>.yaml`, also
  when that commit removed the file. The release's catalog job checks out
  the full history for it. In a shallow clone the build leaves the git
  dates out and says so, because every file would take the date of the one
  commit it has.

  A list page takes the newest date of its items. That can be later than
  the page's last visible change, when a new version changes nothing the
  list shows. It can also be earlier: a changed list template, a changed
  sentence in the page's own file and a lifted yank or advisory do not
  move the date.

  Before #745 145 of the 266 URLs of the live sitemap had no
  `lastmod`, so IndexNow (CAT-11i) sent each of them once and never again.

  - Test: `catalog/test_catalog.py` (`LastmodRules`)
  - Since: #745

- CAT-83a: A pull request that changes the text of a page under
  `catalog/site/content/` that CAT-11g names, or of a post, MUST give it a
  `lastmod`, or for a post a `date`, on or after the author date of the
  newest of its commits that changed the file. `seo-guard` (CI-5) MUST
  check it.

  The text is the file without the front matter keys `lastmod`,
  `selected`, `topics`, `tools` and `aliases`, which place or tag a page
  and change no sentence of it. Everything else counts, a typo or a link
  fix too: the rule has no judgement in it. A post dated after the commit
  passes with its `date`, so a queued post needs no `lastmod`.

  `catalog/lastmod_check.py` compares the pull request's head with its
  base. The pages and the keys are listed under `content` in
  `catalog/seo_rules.json`, and `seo-guard` runs script and rules of the
  base commit, then the pull request's own (CI-5). The author date
  survives a rebase. Limits: a pull request merged days after its commits
  keeps the earlier date, a second change on the same day gets no new
  value and IndexNow does not send the page again, and `seo-guard` is not
  a required check (CI-5). The release does not run this check.

  With #745, 7 pages had a text change after their `lastmod` or
  `date` and got the date of that change from git:
  `/guides/actions-runner-controller-dind/` (2026-11-30),
  `/guides/apiserver-dry-run/` and `/guides/config-tools/` (2026-11-23),
  `/guides/how-kadet-hub-works/` (2026-11-13), `/blog/chainsaw-kind/`
  (2026-11-29), `/blog/kapitan-generators-as-supply-chain-artifacts/` and
  `/blog/open-webui-searxng-kubernetes/` (2026-11-07). The first and the
  last changed only their title or description.

  - Test: `catalog/test_catalog.py` (`LastmodCheck`); `seo-guard` step
    "Changed pages raise their lastmod (CAT-83a)"
  - Since: #745

- CAT-83b: The checker of CAT-11d MUST report a sitemap URL without
  `lastmod` where CAT-83 always has a source, a `lastmod` on a page
  CAT-83 leaves undated, one that is no W3C date or more than a day in
  the future, one older than a version the site's `catalog.json` records
  for a generator or recipe page or for `/generators/` and `/recipes/`, and
  a `TechArticle` `dateModified` that is not its day.

  The paths are listed under `lastmod` in `catalog/seo_rules.json`. A tag
  page and `/generators/` need a date only while they show a generator
  card, and `/tags/` needs none, since its only source is a git date that
  a shallow clone does not have. Every other required date comes from a
  file in this repository or from `published`, which the index job writes
  into every record (`release/index.py`), so no entry a submitter
  controls can remove one. On 2026-12-01 a Hugo build with these templates from the live
  `catalog.json` (index serial 148), dated from that index, with the
  image report of the newest rescan and kadet-hub/recipes at main, had no
  finding of this rule: 266 sitemap URLs, 198 with `lastmod` and 68
  without, the start page, `/security/` and its 62 reports,
  `/popularity/`, `/stats/`, `/wanted/` and `/playground/`.

  - Test: `catalog/test_catalog.py` (`test_seo`,
    `LastmodRules.test_checker_reports_missing_wrong_and_stale_dates`)
  - Since: #745

- CAT-84: A guide, a recipe, the quickstart, a post and a generator page
  MUST carry `datePublished` and `dateModified` in their JSON-LD as
  ISO 8601 dates wherever the table below has a source. A guide, a
  recipe, the quickstart and a post MUST also carry them as Open Graph
  `article:published_time` and `article:modified_time`, with `og:type`
  `article`, and show them in a byline as `<time datetime>` with the
  same values. A build MUST NOT take either date from its own time.

  | Page | `datePublished` | `dateModified` |
  |---|---|---|
  | post | its `date`, with its time | its `lastmod`, else `date`, with its time (CAT-36a) |
  | guide, recipe, quickstart, `/try/` | the author date of the commit that added its file, through renames; for a post that moved to `/guides/` (CAT-36e), the post's `date` | the day of the sitemap's `lastmod` (CAT-83) |
  | generator page | the earliest `published` of its versions in the index, yanked ones included | the day of the sitemap's `lastmod` (CAT-83) |

  A `datePublished` later than `dateModified` takes the day of
  `dateModified`, so the two never contradict each other. `view.py`
  reads the commit dates from the history of
  `catalog/site/content/` into `dates.added` of `catalog.json`, like
  the yank dates of CAT-83. A shallow clone has no such date, and its
  guides, recipes and quickstart carry `dateModified` alone. A post that
  moved keeps the date its readers first saw: the moved posts were
  committed up to four days before their `date` (CAT-36e). This needs
  git to pair the move as a rename, which holds for all 17 moves so far.
  A move that rewrites most of the file comes out as a new file, and the
  guide takes the day of the move.

  Ahrefs' Site Audit of the crawl of 2026-12-06 reported 60 article pages
  without machine-readable dates and 17 pages whose date modified was
  missing or did not change with their content. Until this change the 29
  guides, 58 recipes and the quickstart carried `dateModified` without
  `datePublished`, no `article:` meta and no visible date, and the
  generator pages carried neither date. The audit's list of pages was not
  available, so which pages it meant is not known. A change of the
  templates, such as the generator titles of #725, does not move
  `dateModified` (CAT-83), so a page whose text changed that way can
  still be reported as changed without a new date.

  - Test: `catalog/test_catalog.py` (`test_guides_and_recipes_dated`,
    `test_generator_dates`, `LastmodCheck.test_added_dates`)
  - Since: #757

## Checks of the built site

- CAT-11c: Every `img` MUST have a non-empty `alt`, and every page MUST
  link an Apple touch icon.

  The logo next to the site name used `alt=""` as decorative; audit tools
  count that as missing, so it is named at the cost of the name being read
  twice. The touch icon is `favicon.svg` rendered as a 180 by 180 PNG.

  - Test: `catalog/test_catalog.py`
  - Since: #221

- CAT-11b: Headings MUST NOT skip a level, a list of cards MUST sit under
  an `h2`, and a card's name MUST NOT be a heading.

  Card names were first `h2` directly under the page's `h1` (36 `h2`, no
  `h3`), then `h3` under an `h2`, which gave the home page 37 headings
  for little text. Guides for listing pages keep headings for the page
  and its sections, not for every item of a list, and avoid linked
  headings; the cards are a list, which assistive technology can step
  through as such. The home page has a short section on how a version
  gets listed, an `h2` with an `h3` per step, which links the guide of
  CAT-35 for the whole process.

  - Test: `catalog/test_catalog.py`
  - Since: #196, #230, #257

- CAT-11e: A README heading MUST be rendered at most one level below the
  heading before it.

  READMEs come from submitters and may jump from `#` to `###`; rendered
  as written, that breaks CAT-11b and, through CAT-11d, would block every
  deploy until the generator publishes a fixed README. The render hook
  shifts README headings one level down (the page's `h1` is the generator
  name) and clamps each to one below the previous heading, starting below
  the `h2` of the table of contents.

  - Test: `catalog/test_catalog.py`
  - Since: #228

- CAT-11d: Every HTML page of the built site MUST pass the checks of CAT-8a,
  CAT-11 to CAT-11c, CAT-11p, CAT-11q to CAT-11w, CAT-11y, CAT-11z, CAT-67k and CAT-83b, in
  `catalog-tests` and `seo-guard` (CI-5) on the fixture build and in the
  release before the site is deployed. A failure MUST stop the deploy, so
  the previous site stays live.

  Until this change `test_seo` checked 14 listed pages of the fixture
  build, and the release deployed the real site, with the submitters'
  READMEs and descriptions, unchecked. `catalog/seo_check.py` walks the
  built site, prints one finding per line as `CAT-11x: <path>: <message>`
  and exits 1 on any. In the release's catalog job it runs between the
  build and the upload of the Pages artifact, so a finding fails the job
  and the `pages` job does not run.

  Lengths are counted after HTML unescaping, as a browser shows the text.
  The canonical URL must be the absolute URL of the page itself. A Hugo
  alias page (a meta refresh to the new URL) is a redirect, not a page,
  and is not checked; every post that moved to `/guides/` has one
  (CAT-36f).

  README headings are rendered one level below the page's own (`#`
  becomes `h2`), so a README that skips a level, such as `#` followed by
  `###`, fails CAT-11b. The gate does not check README headings, so such a
  version stops every catalog deploy until a new version fixes the README
  or the version is yanked. On 2026-10-15 the 59 pages of the live site's
  sitemap, 36 generator pages with 35 READMEs, had no finding.

  The thresholds and the rules for named pages are in
  `catalog/seo_rules.json`, which the checker reads from its own
  directory. A checker and its rules therefore come from one commit, and
  `seo-guard` runs the pair of the base commit (CI-5). The release runs
  the checker without options. `catalog-tests` and `seo-guard` add
  `--fixture`, because the fixture index lists three generators while
  guides, posts and recipe pages link about 40 generator pages. With
  `--fixture` a link to a generator page the build lacks is not
  reported. On the real site such a link is broken, since generator pages
  keep their URLs (CAT-5). On 2026-11-29 the 262 pages of the live site,
  mirrored with `wget`, had no finding under any of the checks.
  CAT-11w, CAT-11y, CAT-11z and the floor of CAT-11 came later the same
  day. A Hugo build of their templates from the live `catalog.json`,
  `policy/tags.yaml` and kadet-hub/recipes at main had no finding apart
  from links to the SBOM and diff files that only the release writes.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py` (`test_seo`,
    `test_seo_check_finds_violations`, `test_seo_rules_find_violations`:
    one planted violation per rule, and a link to a missing generator page
    reported without `--fixture` only); release step "Check the built site
    (CAT-11d)" in `.github/workflows/release.yml`
  - Since: #227; `seo_rules.json`, `--fixture`, CAT-11p, CAT-11q to
    CAT-11v and CAT-67k: #735; CAT-11w, CAT-11y and CAT-11z: #738

- CAT-11q: Every link the site writes to its own pages and files MUST
  resolve to a file of the build, a fragment MUST name an `id` on the
  target page, and no such link MUST point to a redirect page or to the
  site's host over `http` or under `www.`.

  A link is the `href` of any element, the `src` of `img` and `script`
  and the `action` of `form`, relative or on the site's origin. A link to
  a Hugo alias page (CAT-36f) costs a redirect, so a moved page is linked
  by its new URL. The render hooks give every README and CHANGELOG link
  with a scheme `rel="nofollow"` and point the relative ones into the
  source repository (CAT-7, CAT-36b), so the checker skips nofollow links,
  and a submitter's link to the site cannot stop a deploy. The source of a
  version's "Built for" comes from the generator's `schemas/sources.yaml`,
  which the review reads but no check parses, so it becomes a link only
  when it is an absolute http or https URL. A README fragment stays on its
  page, so on generator and recipe pages, listed
  under `readme_pages` in the rules, a fragment that points into the same
  page is not checked. On 2026-11-29 the live site's 262 pages held 17,355
  links to the site, counted per occurrence and including the SVG `use`
  of the icons, 7,864 of them with a fragment.

  GitHub Pages answers `http://kadet-hub.org/`, `http://www.kadet-hub.org/`
  and `https://www.kadet-hub.org/` with a 301 to `https://kadet-hub.org/`.
  These are the three URLs of Ahrefs' "3XX redirect" warning of 2026-11-29,
  and the first two are its "HTTP to HTTPS redirect" notice. A crawl the same
  day found no other redirect and no page that links one of the three. The
  redirects stay, since they enforce HTTPS and the apex domain. The check
  keeps the site's own links from adding more.

  Ahrefs' notices "nofollow outgoing internal links" (3 pages) and
  "nofollow and dofollow incoming internal links" (2 pages) are README
  links. The READMEs of docker, kubernetes and cloudnative-pg link
  `/generators/kubernetes/` and `/generators/prometheus-operator/` by
  absolute URL. Ahrefs' counts match the crawl when a page's links to itself
  are left out; with them, 38 generator pages have nofollow README links
  into the site. They stay nofollow (CAT-7).

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`)
  - Since: #735

- CAT-11r: Every URL of `sitemap.xml` MUST be a page of the build that is
  not `noindex`, whose canonical URL is that URL, whose path segments are
  slugs and that another page links. `robots.txt` MUST NOT disallow any
  path.

  A slug is lower-case letters and digits joined by single hyphens or
  dots; the dots are for API groups under `/kinds/`. A sitemap page that
  no other page links is an orphan: a crawler reaches it only through the
  sitemap. Any link of CAT-11q from another page counts, so the link from
  a recipe page to its image report does. On 2026-11-29 each of the 262
  sitemap URLs had one.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`)
  - Since: #735

- CAT-11s: Every page MUST set `lang` on `html` and a viewport `meta` with
  `width=device-width`, and every `img` MUST have `width` and `height`.

  Without its size the browser reserves no room for an image, and the text
  below moves when it loads. README images become links (CAT-7), so only
  the site's own images count. On 2026-11-29 the logo in the header was
  the only one.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`)
  - Since: #735

- CAT-11t: Every JSON-LD block MUST parse, and the home page MUST carry
  `WebSite` and `Organization` (CAT-11a), a post `BlogPosting` (CAT-36a),
  a guide, a recipe and the quickstart `TechArticle` (CAT-11g) and a
  generator page `SoftwareSourceCode` (CAT-11).

  `ld` in the rules maps a path pattern to its types. The checker reads
  the `@type` of each block and of its `@graph`. It does not check the
  properties against schema.org.

  Ahrefs' Site Audit of 2026-11-29 reported 146 article pages without
  Article schema and one product page without Product schema. Ahrefs picks
  these page types with a classifier, and the audit's list of pages was not
  available, so which pages it meant is not known. `BlogPosting` and
  `TechArticle` are schema.org types below `Article`. Google's Article
  documentation names `Article`, `NewsArticle` and `BlogPosting`.
  Generator, tag, kind, report and legal pages are not articles and carry
  no `Article` type. No page carries `Product`. Google's Product markup
  is for pages where a product is sold or reviewed, and a generator is
  free source code, which `SoftwareSourceCode` describes.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`)
  - Since: #735

- CAT-11u: A page MUST load scripts, stylesheets and fonts only from the
  site's origin or one that `origins` in the rules names, its CSP
  `script-src`, `style-src` and `font-src` MUST allow no more, and the
  CSS, JavaScript and fonts it loads MUST stay within `budget`. Each
  stylesheet MUST also stay within the budget's `css_gzip` once gzip
  compresses it.

  `origins` names none, so `'self'` is all a page may load these from.
  The counter's origin is in `img-src` and `connect-src` only (CAT-25),
  which this check does not read. The budget counts the uncompressed bytes
  of the stylesheets and scripts a page names and of the fonts those
  stylesheets reference with `url()`, whether the browser fetches a font
  or not. It does not count what a script fetches while it runs, such as
  the playground's files. Each budget is the largest page of the live site
  on 2026-11-29 plus about 10 percent (own calculation):

  | | Largest page, bytes | Budget, bytes |
  |---|---|---|
  | CSS | 90,876 on `/`: `style.css` 51,873 and `harbour.css` 39,003 (CAT-71b), in the build of this change | 100,000 |
  | JavaScript | 41,515 on `/playground/`: `theme.js`, `playground.js`, `site.js`, `count.js` | 46,000 |
  | Fonts | 52,956: Sora 30,136 and Manrope 22,820 | 58,000 |

  `css_gzip` is 14,000 bytes for one stylesheet, compressed by Python's
  `gzip` at level 9. It keeps each file below the 15 kB of Ahrefs'
  finding on `style.css` (CAT-11z, CAT-71b) and leaves room for a server
  that compresses less tightly. GitHub Pages served the 100,784 bytes of
  `style.css` before CAT-11z as 21,942 bytes, 1.9 percent more than the
  21,529 bytes of level 9 (own measurement, 2026-11-29). The checker
  reports a stylesheet above it once, not for every page that loads it.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo`, `test_seo_rules_find_violations`)
  - Since: #735; the CSS budget of 100,000: #738; `css_gzip`: this change

- CAT-11v: Every page that `queries` in the rules names MUST have every
  word of its primary query in its title, its `h1` or the first
  paragraph after the `h1`.

  On a guide the first paragraph after the `h1` is the lead, which shows
  its description (`prose.html`). Words are runs of letters and digits
  compared in lower case, so "initContainers" matches "initcontainers"
  and "cert-manager" counts as two words.

  `queries` names the four guides below by their built page, such as
  `guides/talos-machine-config/index.html`. The operator chose each
  primary query on 2026-11-29 from search suggestions and a web search
  outside Google. Search volumes are tbd. The suggestions were checked
  again the same day with Google's and DuckDuckGo's suggestion endpoints:

  | Page | Primary query | Intent | Suggestions on 2026-11-29 |
  |---|---|---|---|
  | `/guides/cert-manager-helm-chart-patches/` | cert-manager helm chart initcontainers | add an init container with the official chart | in neither engine; the secondary query "trust-manager helm chart" completes in both |
  | `/guides/kustomize-json-patch-helm-chart/` | kustomize json patch add to array | append to or insert into a list of a rendered object | Google completes "kustomize json patch add to" to it, DuckDuckGo does not |
  | `/guides/actions-runner-controller-dind/` | gha-runner-scale-set dind image | pull the dind container's image from another registry | in neither engine; Google completes "gha-runner-scale-set dind" to "gha runner scale set dind" |
  | `/guides/talos-machine-config/` | talos machine config per node | write one machine config for each node | in neither engine |

  A page leaves `queries`, or changes its query, only after a pull
  request of its own (CI-5).

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`)
  - Since: #735; the four guides: #736

- CAT-11w: Every guide and every kind page (CAT-29b) MUST have followed
  links from at least two other pages.

  Ahrefs' Site Audit of 2026-11-29 reported 81 pages with only one
  followed link from another page of the site. A crawl of the live sitemap
  the same day found the same 81 once a page's links to itself are left
  out. They were the 16 kind pages, linked only from `/kinds/`, and 58
  recipe and 4 generator image reports (CAT-39b), linked only from their
  recipe or generator page. The guides "Helm vs Terraform" and
  "ingress-nginx Gateway API migration" were linked only from `/guides/`,
  and `/tags/helm/` is a tag no listed generator carries. `/security/`
  links every report since #735 (CAT-39d), generator pages link their kind
  pages (CAT-82), and a guide on the same subject links each of the two
  guides.

  `linked_twice` in the rules holds the path patterns. Tag pages and
  image reports are not among them. Their links depend on the index and on
  the rescan, so one of them with a single link would stop the deploy
  (CAT-11d). A kind has a page only while two generators render it, and
  each of their pages links it.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`,
    `Site.test_kind_pages_for_kinds_two_generators_render`)
  - Since: #738

CAT-11x stays unused: CAT-11d writes it as the placeholder in the format of
a finding.

- CAT-11y: `/generators/`, every tag page and every kind page MUST carry
  schema.org `ItemList` JSON-LD with one `ListItem` per generator card, in
  the order of the cards, with `position` counted from 1 and the card's
  generator page as `url`. A page without generator cards MUST NOT carry
  `ItemList`.

  These are the site's category pages, each a list of generators whose
  cards link the generator pages. On 2026-11-29 Ahrefs reported 11 category
  pages without ItemList, which 11 is not known (CAT-11t). The live site
  had 27 pages with generator cards: `/generators/`, 10 tag pages and 16
  kind pages. The markup takes Google's form for a summary page, `@type`,
  `position` and `url` per item. Google shows ItemList carousels only for
  courses, movies, recipes and restaurants, so the markup is for other
  readers of structured data. The checker compares the `ItemList` with the
  links of the cards (`a.stretched` in `ul.cards`), so the two cannot
  drift apart.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`,
    `Site.test_kind_pages_for_kinds_two_generators_render`)
  - Since: #738

- CAT-11z: The published `style.css` and `harbour.css` MUST carry no
  comments.

  `catalog/build` removes them after Hugo copies the files; the source in
  `static/` keeps them. Ahrefs reported `style.css` as larger than 15 kB,
  its limit for a CSS file. Its help article does not say whether it counts
  compressed bytes. Without its 87 comments the file has 90,787 instead of
  100,784 bytes, and gzip at level 9 makes 16,599 instead of 21,529 bytes
  of it (own measurement on the file of this change). GitHub Pages serves
  it with gzip. The file stayed above 15 kB either way, until CAT-71b
  moved the figure's rules to `harbour.css`. The checker reports a
  comment in any stylesheet a page loads.

  - Test: `catalog/seo_check.py`; `catalog/test_catalog.py`
    (`test_seo_rules_find_violations`); `catalog/browser.mjs` renders the
    published files (`InChrome.test_rendered_pages`)
  - Since: #738; `harbour.css`: this change

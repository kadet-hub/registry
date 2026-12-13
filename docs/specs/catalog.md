# Kapitan generator marketplace: Catalog

Status: Approved
Code: `catalog/`, `policy/tags.yaml`, `.github/ISSUE_TEMPLATE/`, `docs/authors.md`, `README.md`, `docs/consumers.md` (CAT-34d, CAT-34e, CAT-38b)
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

These topics have their own file. Everything else is still here.

| File | Holds |
|---|---|
| [catalog-site.md](catalog-site.md) | Site, build and data |
| [catalog-titles.md](catalog-titles.md) | Titles and search queries |
| [catalog-checks.md](catalog-checks.md) | Dates and checks of the built site |
| [catalog-generators.md](catalog-generators.md) | Generators and compatibility |
| [catalog-overviews.md](catalog-overviews.md) | Kinds, tags, requests, statistics and image reports |
| [catalog-recipes.md](catalog-recipes.md) | Recipe pages |

## Catalog

- CAT-9: Tables, long values outside code, such as a digest in a table,
  and, below 48rem, code blocks MUST wrap instead of scrolling
  horizontally.

  Below 48rem a line of code wraps between its tokens and hangs four
  characters under its own indentation. A token is a word, or a piece of
  a word longer than 24 characters cut after a slash, an `@`, a comma or
  a JSON key; it breaks only when it alone is longer than the line
  (CAT-9g). From 48rem code keeps its lines (CAT-9f).

  A word wider than the phone still widened a page. On 2026-11-29
  `/generators/talos/` was 732 px wide at a 360 px viewport, because a
  code line of its README held a longer word than the phone is wide. The
  README is an item of the main column's grid (`.stack`), and a grid
  item is never narrower than its content unless its `min-width` is 0.
  Every item of `.stack` now has `min-width: 0`, as the items of
  `.with-rail` had. The README and its code then take the column's width
  and the word breaks.

  - Test: `catalog/test_catalog.py` (partial: the markup);
    `catalog/browser.mjs` (CAT-9: no page scrolls sideways at 375 px;
    `test_rendered_pages` gives `/generators/demo/` a README with a code
    line and a table cell holding a 100-character image reference, which
    fails the check without the `min-width`); manual: 375 px, no code
    block scrolls sideways
  - Since: #45; code limited to below 48rem: #710; the items of `.stack`:
    #735

- CAT-9f: From 48rem a line of code MUST NOT wrap.

  A wrapped line of YAML or of a command reads as two. A block wider than
  its box scrolls sideways and says so with a "scroll" mark at its edge
  until its end shows; `site.js` sets the mark. The panels of CAT-9h fit
  their boxes instead.

  - Test: `catalog/test_catalog.py`
    (`Site.test_code_keeps_its_lines_from_48rem`: `pre` keeps
    `white-space: pre` from 48rem, and `site.js` marks a `pre` wider
    than its box)
  - Since: #710

- CAT-9g: A line of code MUST NOT break inside a token, unless the token
  alone is longer than the line.

  - Test: `catalog/test_catalog.py`
    (`Site.test_code_keeps_its_lines_from_48rem`: the token spans of the
    figure's and the generator page's panels); manual: 375 px, the
    figure and a generator page
  - Since: #711

- CAT-9h: At 1024 and 1440 px a code panel whose lines the site writes
  itself MUST NOT scroll sideways: the panels of the harbour figure
  (CAT-66), the panels of the live edit (CAT-68), and the Inventory and
  Verify panels of each listed version on a generator page (CAT-74).

  The site shortens the digests in these lines (CAT-64) and folds their
  commands at their flags (CAT-66n) until they fit. Every other code
  panel may be wider than its box, such as the badge snippet of CAT-32a,
  152 characters without a space for kubernetes, or code from a
  generator's README: from 48rem it scrolls sideways with the mark of
  CAT-9f, and below 48rem it wraps as CAT-9 and CAT-9g say.

  - Test: `catalog/browser.mjs` through `InChrome.test_rendered_pages`:
    every `pre` of these panels has no more width than its box at 1024
    and 1440 px
  - Since: #711

- CAT-9c: Every inventory entry and command outside the harbour figure
  and the live edit (CAT-66, CAT-68) MUST have a copy button.

  The figure and the live edit record one run, with prompts and output
  in one block, and nothing in them is meant to be copied. The commands
  a visitor runs stand on the generator pages (CAT-2) and in the
  quickstart (CAT-40).

  - Test: `catalog/test_catalog.py` (partial: the markup)
  - Since: #45; the exception for the figure and the live edit: not
    implemented

- CAT-9a: Below 48rem the site header MUST be one row with a menu button
  that opens the nav as a list below it.

  At 393 px, an iPhone 15, the ten nav links wrapped into four
  right-aligned rows and the header was 150 px tall; the eleven tag chips
  took five rows, and the sticky filters covered 354 px of a 660 px
  viewport, more than half of every scrolled screen. The menu follows
  GitHub's mobile header: brand, theme button, menu button; Escape closes
  the open menu. The filters scroll with the page; the search is at the top
  of the list, one scroll up. The start page's hero has no buttons
  (CAT-67).

  The menu button and the tag button of CAT-9d are added by `site.js`.
  Without JavaScript the nav and the chips stay open, so every link and
  tag remains reachable.

  - Test: `catalog/test_catalog.py` (`test_mobile_header_and_filters`,
    partial: markup and stylesheet); manual: 393 px viewport, the menu
    opens and closes
  - Since: #309

- CAT-9d: Below 48rem the tag chips of `/generators/` MUST be collapsed
  behind a "Filter by tag" button that counts the selected tags.

  - Test: `catalog/test_catalog.py` (`test_mobile_header_and_filters`,
    partial: markup and stylesheet); manual: 393 px viewport, the tag
    filter opens and closes
  - Since: #309 on `/`; at `/generators/`: #710

- CAT-9e: Below 48rem the filters of `/generators/` MUST NOT stay fixed
  while the visitor scrolls.

  - Test: `catalog/test_catalog.py` (`test_mobile_header_and_filters`:
    the rule `.filters { position: static; }`); manual: 393 px viewport,
    filters not sticky
  - Since: #309 on `/`; at `/generators/`: #710

- CAT-9b: The fact labels of a generator page, the check line of each
  version and the generator name of each row on `/compatibility/` MUST
  wrap only between words.

  CAT-9 rests on `overflow-wrap: anywhere` on `body`, which makes the
  smallest width of any box one character. A flex item or a column with a
  fixed share then shrinks to that width. On the live site at 375 px on
  2026-11-12, "Source" and "Image security" in the facts broke into
  pieces such as "So urc e", the check line under every version split
  into columns ("Checke d by the", 46 broken words on the `kubernetes`
  page), and the stacked rows of `/compatibility/` kept the 16 % width of
  the first column, so "argocd" showed as "argo cd". At 1280 px "Image
  security" still broke. Labels now keep their width, the check line is
  one block of text, and the stacked rows drop the column width. Digests
  and other long values still break anywhere.

  - Test: `catalog/test_catalog.py` (`Site.test_words_wrap_between_words`,
    partial: the stylesheet rules); manual: 375 px, no broken word on a
    generator page or `/compatibility/`
  - Since: #680

- CAT-54: Text MUST reach a contrast of at least 4.5:1 against its
  background in the light and the dark theme.

  4.5:1 is the WCAG 2.2 AA level for text below 24 px. It applies to all
  text here, since every pair of colour tokens reaches it; "Visual
  identity" lists the lowest pairs. The failures came from
  text faded with `opacity`. Measured in Chrome on the live site on
  2026-11-12, the version permalink "#" had 2.64:1 in light and 3.31:1 in
  dark, and the date of a yanked version 4.47:1 in light. The count in a
  selected tag chip had 4.34:1 in light and 4.33:1 in dark, calculated
  from the tokens and the rule's opacity. Text is therefore not faded. A
  yanked version is marked by its "yanked" pill and its reason. A
  disabled control stays faded, which WCAG exempts.

  Chrome's default placeholder grey has 3.71:1 on the dark field. On
  2026-11-13 the live site showed it in four fields: the home page
  search, the version field of the compatibility selector, the Mastodon
  server field under a post and the playground's parameter filter. Only
  the recipe finder's placeholder took `--text-muted`. The stylesheet now
  gives every placeholder `--text-muted`, which has 8.78:1 in light and
  7.59:1 in dark on `--surface`, the background of all six fields, the
  start page's search (CAT-67b) included.

  - Test: `catalog/test_catalog.py` (`Site.test_text_reaches_aa`,
    partial: the token pairs and the `opacity` rules of the stylesheet,
    not the rendered page; `Playground.test_placeholders_reach_aa`,
    partial: every field with a placeholder on the pages of the fixture
    build with the playground gets the rule, the field's background is
    not checked)
  - Since: #680; the ratios of the Harbour tokens: #710

- CAT-55: Every link and control MUST meet WCAG 2.2 success criterion
  2.5.8: a target of at least 24 by 24 px, or the space around a smaller
  one that the criterion allows.

  The popularity score on a card is a link of 16 by 22 px on top of the
  card's own link, and the version permalink, 18 by 25 px, sits inside
  the version's summary, which is a control too. Neither has the space
  the criterion allows, measured at 375 and 1280 px on 2026-11-12. Both
  now have a minimum size of 24 px. Links inside a sentence are exempt
  under the criterion.

  - Test: `catalog/test_catalog.py` (`Site.test_targets_reach_24px`,
    partial: the stylesheet rules of the two links); manual: 375 px, no
    link or control outside text below 24 px that overlaps another target
  - Since: #680

- CAT-81: `/about/` MUST say how the guides are tested, in statements a
  reader can check in the repositories it links, and MUST name no person.
  The footer of every page MUST link it.

  Guides and posts are signed "kadet-hub maintainers" (CAT-11g, CAT-36a),
  and the operator decided on 2026-11-29 that the page names no person
  either. It says where the code of a guide runs and which checks the
  catalog's own tests apply to every guide.

  - Test: `catalog/test_catalog.py` (`Site.test_about_page`)
  - Since: #736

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

- CAT-36: The site MUST have a blog at `/blog/` that lists every post
  under `catalog/site/content/blog/`, newest first with its date, and an
  Atom feed of the posts at `/blog/index.xml`. Each post MUST show its
  date and have a Markdown variant (CAT-28).

  Posts live on the site's own domain, so links to them count for
  kadet-hub.org and the SEO check (CAT-11d), sitemap and Markdown
  variants cover them without another build or deploy. A subdomain would
  need its own DNS record and deploy, and search engines rank it largely
  apart from the main site. A post appears here first; elsewhere it goes
  as an excerpt with a link, or as a copy that the other site keeps out of
  its index, which Google recommends since 2023 instead of a cross-domain
  canonical.

  The release feed at `/index.xml` (CAT-18) stays limited to published
  versions, so its subscribers get no posts; the blog and its posts
  announce the blog feed in their `<head>`. A post is a Markdown page with
  a `date`; it gets the `post` layout from the `/blog/*` cascade in
  `catalog/site/hugo.toml` and comes in through a maintainer pull request
  like a guide.

  - Test: `catalog/test_catalog.py`
  - Since: #271, #308

- CAT-36e: An article that has to stay correct while the tools it covers
  change, such as a comparison, a how-to or a migration, MUST be a guide
  under `/guides/`. A post MUST have an occasion: a stack walkthrough
  (CAT-45), a release (CAT-36b), a finding or an announcement. An article
  MUST appear as a post first and MAY move to `/guides/` only once its date
  has passed and kadet-hub/outreach has published it on dev.to and
  Bluesky.

  A guide is maintained. It carries `lastmod` (CAT-11g) and no `date`, and
  a change in a tool it covers changes its text. A post stays as it was on
  its date, and its `lastmod` marks a later change of its text (CAT-36a,
  CAT-83a). Which one
  an article is follows from its text, not from its title. A comparison
  measured once is still a comparison: readers come to it from a search
  for the comparison, and a result that no longer holds misleads them for
  as long as the page is up.

  The blog feed is what kadet-hub/outreach publishes on dev.to (OUT-1
  there) and links on Bluesky (OUT-23 there), and the daily schedule of
  CAT-36a is built from queued posts. A guide is in neither, so an
  article that started as a guide would never reach dev.to or Bluesky,
  and moving a queued post would leave its day empty. A post is on dev.to
  when a closed issue labelled `devto` in kadet-hub/outreach names its URL
  (OUT-4 there), and on Bluesky when a closed issue labelled `bluesky`
  does (OUT-25 there).

  On 2026-11-07, 16 of the 40 posts moved to `/guides/` by this rule.
  Ten more are guides by their text and stay posts until both conditions
  hold: eight were queued for 12 to 22 November 2026, and two were not on
  dev.to yet. `nextcloud-helm-chart-bitnami`, one of those two, moved on
  2026-11-10. Among the posts that stay for good, `chainsaw-kind` and
  `docker-tag-and-digest` report what the examples CI and the recipes ran
  into at the time, and `kubectl-wait-null-conditions` one failure on one
  day.

  Related: CAT-18, CAT-36a.

  - Test: `catalog/test_catalog.py` (`test_moved_posts`, partial: dates
    and layouts; which article is a guide is a review question); manual:
    the closed `devto` and `bluesky` issues for the post's URL before it
    moves
  - Since: #650, #665, #666

- CAT-36f: A post that moves to `/guides/` MUST keep its URL
  `/blog/<name>/` as a Hugo alias whose page redirects to the guide at
  once, with `content="0; url=<guide URL>"`, and its Markdown variant
  `/blog/<name>/index.md` (CAT-28) as a stub that links the guide and the
  guide's variant by absolute URL. Both MUST stay.

  GitHub Pages has no server-side redirects, so the redirect is the page
  Hugo writes for each entry of `aliases`: a meta refresh of 0 seconds and
  a canonical link to the guide, from Hugo's built-in alias template
  (checked with Hugo 0.168.0). The site has no alias template of its own. Google reads an instant meta refresh as a
  permanent redirect and a delayed one as temporary ("Google Search
  interprets instant meta refresh redirects as permanent redirects",
  [Redirects and Google Search](https://developers.google.com/search/docs/crawling-indexing/301-redirects)).
  For a site move it asks to keep redirects "for as long as possible,
  generally at least 1 year"
  ([site moves](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes)).
  The aliases stay without an end date, because the READMEs in
  kadet-hub/examples and the dev.to copies link the old URLs, and an
  alias is one small file.

  Hugo leaves alias pages out of `sitemap.xml`, so the sitemap names the
  guide only, and CAT-11d skips them as redirects.

  Hugo renders aliases only for HTML output formats, so the old `index.md`
  needs a file of its own (`pageRenderer` in `hugolib/site_render.go`,
  Hugo 0.168.0). The guide's Markdown template `prose.markdown.md` writes
  one per entry of `aliases` with `resources.FromString` and `.Publish`,
  so the next move needs no list kept by hand. The stub has the guide's
  title and the absolute URLs of the guide and of its variant. It leaves
  out the guide's text, so there is no second copy to index. A published
  resource is not a page, so `sitemap.xml` and `llms.txt` (CAT-16) do not
  list it.

  - Test: `catalog/test_catalog.py` (`test_moved_posts`)
  - Since: #650, #654

- CAT-36g: A page of the site that links a moved post MUST link the
  guide's URL.

  The site-move guidance asks to change internal links to the new URLs,
  so a reader on the site does not pass through a redirect. Links from
  other repositories, such as the READMEs in kadet-hub/examples, reach
  the guide through the alias.

  - Test: `catalog/test_catalog.py` (`test_moved_posts`, partial: the
    content and layouts of this repository, not READMEs and descriptions
    the build fetches)
  - Since: #650

- CAT-36a: A post page MUST show a byline (author, publication date, an
  update date only when `lastmod` is later, reading time), the post's
  description as a lead, a contents list when the post has 800 words or
  more, a link on every heading, a copy button on every code block, links
  to discuss and edit the post, up to three related posts by shared
  `topics`, and the next older and newer post. The page MUST carry
  `BlogPosting` JSON-LD with headline, description, image, publication and
  update dates, and the maintainers as an `Organization` author, and
  `og:type` `article`. Body text MUST be 18 px and span the column
  (CAT-76); code blocks scroll sideways instead of wrapping.

  The choices follow published guidance rather than taste. Google asks
  for a visible, labelled date that matches `datePublished` and
  `dateModified`, a byline that leads to the author, and recommends
  `headline`, `image`, the dates and `author` for Article structured data
  ([publication dates](https://developers.google.com/search/docs/appearance/publication-dates),
  [Article](https://developers.google.com/search/docs/appearance/structured-data/article)).
  Readers scan: in Nielsen's study 79 % scanned, and concise, scannable
  text measured 124 % more usable
  ([NN/g](https://www.nngroup.com/articles/how-users-read-on-the-web/)),
  hence the lead, the contents list and the anchors. WCAG 1.4.8 sets a
  line height of at least 1.5. The author is
  the maintainers as an organization because the site names no person
  (the imprint is `tbd`).

  The heading link carries no text; CSS draws its "#". Medium's import
  copies text, so a "#" in the markup ended up after every imported
  heading (checked 2026-10-17).

  The update date comes from `lastmod` in the front matter. Every change
  to the text of a published post sets it (CAT-83a), a typo fix too, so
  the byline, the structured data and the sitemap say the same.
  A post dated in the future stays out of the build until the first
  scheduled release run on or after that date (CAT-36h), which schedules
  posts without another mechanism. A queued
  article post is dated on the first day after the newest post that is
  not a Monday and has no post yet, so the blog gains one post a day;
  Mondays belong to the release posts (CAT-36b).
  The six posts queued for Tuesdays up to 1 December 2026 were instead
  published together on 21 October 2026, and so were the five posts on
  Helm chart patches queued for 22 to 27 October. Topics are
  front matter only; there are no topic pages, since `/tags/` belongs to
  the generator tags (CAT-18). A newsletter and comments were left out,
  because they need third-party code the CSP does not allow.

  Each post has its own Open Graph image (CAT-58), although no
  measurement shows that it brings more clicks than one image for the
  whole site. Buffer's 2026 data compares post formats by interactions,
  not clicks, and no published test compares a per-post image with a
  generic one ([Buffer](https://buffer.com/resources/data-best-content-format-social-media/)).
  The reason is the feed. The blog publishes a post a day, and every
  share on Mastodon, LinkedIn, Threads and dev.to showed the same
  `og.png`, so a reader could not tell two posts apart. The effect is
  checked with GoatCounter's referrers (CAT-25) per network, over the
  four weeks before and the four weeks after the first deploy with the
  cards. Growth of the site and the mix of posts in both periods
  confound that comparison.

  Related: CAT-36, CAT-11d.

  - Test: `catalog/test_catalog.py` (`test_blog_post_page`); the width
    of the text: the checks of CAT-76
  - Since: #272, #278; lines across the column: #732

- CAT-36h: `release.yml` MUST run on two daily schedules, at 04:17 and
  10:47 UTC.

  GitHub starts scheduled workflows late. In 40 scheduled runs from 25
  October to 22 November 2026 none was skipped, but the 04:17 run started
  between 11:20 and 13:35 UTC and the 10:47 run between 16:44 and 20:41
  UTC. On 11 and 12 November the 04:17 run had not started by 05:00, which
  this lateness explains; on 11 November the day's post went out only
  after a manual dispatch. The rescan of `scheduled.yml` (04:23) starts
  about two minutes after the first run and takes about 40 minutes, so
  the first run's catalog shows the previous day's security report and
  the second run is the one that shows the day's rescan (CAT-39c). The
  second run also publishes a post dated that day when the first is
  missing. Like every release run, it also runs the publish jobs, which
  push only a version that no earlier run published (PUB-2). When both
  runs succeed, the second publishes nothing, builds the same site again
  and refreshes the counts of CAT-20.

  - Test: `catalog/test_catalog.py` (`Schedule.test_two_daily_runs`)
  - Since: #674

- CAT-36b: For every week from Monday 12 October 2026 in which at least
  one version was published and is not yanked, the blog MUST have a post
  dated the following Monday at `/blog/releases-<monday>/`, with one line
  per generator: its versions of that week, "new" when its first version
  is among them, and links to the generator page and to the CHANGELOG at
  the source commit of the newest of them. Below the lines, the post MUST
  show each generator's CHANGELOG sections of that week's versions, at most
  15 lines per generator, ending with a "Full changelog" link to that
  CHANGELOG when lines were cut.

  The post is generated at build time from the index, through the content
  adapter, so no one writes or commits it, and it enters the blog feed and
  the outreach pipeline like a written post. A week's post is dated after
  the week ends; Hugo leaves future-dated pages out, so a post appears
  complete with the first daily build on that Monday. Article posts do
  not share its day (CAT-36a). Grouping by generator keeps
  a week of upstream bumps to one line each. The week of 5 October, when
  the first 30 versions were imported, has no post; the launch post covers
  it.

  The sections come from the CHANGELOG.md in the artifact layer of the
  generator's latest listed version, which the catalog job pulls for the
  README (CAT-7) and which holds the earlier entries too. A version's
  section starts at a heading that names the version as QA-1 matches it,
  so 1.2.0 matches neither 1.2.0-rc.1 nor 11.2.0, and ends at the next
  heading of the same or a higher level; lines inside fenced code are not
  headings. `catalog.json` keeps the sections next to the README, and a
  build that reuses the README of an unchanged digest reuses them, so each
  layer is still pulled once (CAT-23). The 15 lines count over the week's
  versions, newest first; a cut inside a fenced code block closes the
  fence. A generator without CHANGELOG.md, without a section for the
  week's versions or whose layer was not read keeps its line only.

  Since the text is the latest version's, a later version that edits an
  older entry changes a published post, and the post of 12 October changed
  when the sections were added. Generated posts have no `lastmod`, so
  neither shows an update date (CAT-36a).

  The text is the generator author's, reviewed with the tree like the
  README, and is rendered like it: the control characters of CAT-27 are
  removed, raw HTML is omitted, the shortcode delimiters `{{<` and `{{%`
  are escaped so the text cannot call a shortcode, links and images
  resolve relative targets against the source commit, and every link
  carries `rel="nofollow ugc"`. A section's headings sit at least one level
  below the post's `h3` for the version and at most one level below the
  heading before them (CAT-11b), including headings nested in lists or
  written with underlines. The Markdown variant (CAT-28) carries the same
  text with the same heading levels where they are written with `#`, and
  keeps raw HTML as CAT-28 does for the README.

  - Test: `catalog/test_catalog.py` (`ReleaseDigest`)
  - Since: #280, #289

- CAT-36c: Every post page MUST link to sharing the post on LinkedIn,
  Bluesky, X, Hacker News and Reddit and to cross-posting it to dev.to,
  each link carrying the post's canonical URL and, where the network takes
  one, its title, URL-encoded. Other pages MUST NOT carry these links.

  The links are plain `<a>` elements with the values in the query string,
  so they work without JavaScript. They load nothing from the networks and
  set no cookie; a network learns of the post only when the visitor
  follows its link. Each opens in a new tab with `rel="nofollow noopener
  noreferrer"`: Google asks for `nofollow` on links it should not crawl
  from the site
  ([qualifying outbound links](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links)),
  and every target is a compose form behind a login. They point to other
  origins, so the sitemap and the CAT-11d check do not see them, and the
  Markdown variant (CAT-28) does not carry them.

  Guides and recipes have layouts of their own and no share links; the
  weekly release posts (CAT-36b) are posts and have them.

  | Network | Link | Source, checked 2026-10-20 |
  |---|---|---|
  | LinkedIn | `https://www.linkedin.com/sharing/share-offsite/?url=<url>` | LinkedIn's documentation describes only the Share Plugin, which loads `platform.linkedin.com/in.js`; the URL redirects to LinkedIn's share form |
  | Bluesky | `https://bsky.app/intent/compose?text=<title> <url>` | [Action Intent Links](https://docs.bsky.app/docs/advanced-guides/intent-links) |
  | X | `https://x.com/intent/tweet?text=<title>&url=<url>` | [Web Intent](https://docs.x.com/x-for-websites/post-button/guides/web-intent), which does not name `intent/post` |
  | Hacker News | `https://news.ycombinator.com/submitlink?u=<url>&t=<title>` | [bookmarklet](https://news.ycombinator.com/bookmarklet.html) |
  | Reddit | `https://www.reddit.com/submit?url=<url>&title=<title>` | no current documentation; `GET_submit` in reddit-archive/reddit reads both, and reddit.com accepts them |
  | dev.to | `https://dev.to/new?prefill=<front matter and excerpt>` | `ArticlesController#new` and `Articles::Builder` in forem/forem |
  | Mastodon (CAT-36d) | `https://<server>/share?text=<title> <url>` | `render_initial_state` in mastodon/mastodon v4.7.3 |

  Hugo's `urlquery` encodes the values and writes a space as `+`, which
  query-string parsers read as a space; checked in the source for Bluesky
  (`URLSearchParams`) and for Arc's `urldecode`, which Hacker News runs on.

  dev.to has no intent for sharing a link: `/new?prefill=` opens its
  editor with a draft, after a sign-in. The draft is front matter with the
  title in double quotes, `published: false` and `canonical_url` set to the
  post, then the description and a link to the post, so the copy is an
  excerpt with a link (CAT-36). Forem's default editor reads only the title
  and the text after the front matter: the visitor sees the quotes and
  sets the canonical URL under the post's options. The Markdown editor
  with front matter reads all of it.

  The icons are inline SVG in `currentColor`, so they follow the theme:
  Bluesky, X, Hacker News (Y Combinator), Reddit, dev.to and Mastodon from
  Simple Icons 16.35.0 (CC0). Simple Icons no longer has LinkedIn; its
  "in" is drawn for this site. Every link is an icon button named by
  `aria-label`, such as "Share on X".

  - Test: `catalog/test_catalog.py` (`test_share_links`)
  - Since: #307

- CAT-36d: With JavaScript, a post page MUST offer sharing on Mastodon
  through a server the visitor enters, and MUST offer the browser's share
  menu when `navigator.share` exists.

  Mastodon has no central instance to link to. A form asks for the server,
  such as `mastodon.social`, accepts a host name only, and opens
  `https://<server>/share?text=<title> <url>` in a new tab. Mastodon's
  share page joins `title`, `text` and `url` into the draft; the link uses
  `text` alone. The server is kept in `localStorage` under `mastodon`,
  read and written in `try`/`catch` so blocked storage only means asking
  again; the privacy page names the key (LEG-1). A share service that
  picks the server for the visitor would put a third party between them
  and was left out.

  The share button hands title and canonical URL to `navigator.share`;
  closing the menu is not an error. Form and button are `hidden` in the
  markup and shown by `site.js`, so without JavaScript, or without the
  API, a visitor has the CAT-36c links.

  - Test: `catalog/test_catalog.py` (`test_share_links`; partial: the
    markup, the script runs in the browser); manual: the post in Chromium
    at 375 px and 1280 px, light and dark, sharing on Mastodon with a
    server entered and remembered, and the share button with
    `navigator.share` present and absent
  - Since: #307

- CAT-53: Every page MUST carry `<link rel="me"
  href="https://hachyderm.io/@kadethub">` in its `<head>`. Every post page
  MUST also carry `<meta name="fediverse:creator"
  content="@kadethub@hachyderm.io">` there.

  `@kadethub@hachyderm.io` is the project's Mastodon account. Mastodon
  shows a link in a profile's metadata as verified when the linked page
  has an `a` or `link` element with `rel="me"` whose `href` is the
  profile URL, compared without case. It accepts only https links, does
  not run JavaScript and reads at most the first 1 MB of the response.
  The `link` element sits at the top of the `<head>`, so a long page
  cannot push it past that limit. This is `VerifyLinkService` and
  `Account::Field` in mastodon/mastodon v4.7.5, and the
  [verification docs](https://docs.joinmastodon.org/user/profile/#verification).

  Mastodon checks a link only when the profile is saved with a link that
  is not verified yet (`UpdateAccountService#check_links`). The owner
  therefore adds `https://kadet-hub.org` to the profile metadata after the
  first deploy that carries the element, or saves the profile again.

  Since Mastodon 4.3.0 a link preview names the author's account when the
  page's `<head>` has a `fediverse:creator` meta tag, read from `name` or
  `property`. Mastodon credits the account only when its owner lists the
  page's domain under "Author attribution" in the profile settings, so the
  owner adds `kadet-hub.org` there. This is `LinkDetailsExtractor`,
  `FetchLinkCardService` and `Account::AttributionDomains` in v4.7.5, the
  [v4.3.0 release notes](https://github.com/mastodon/mastodon/releases/tag/v4.3.0)
  and the [attribution docs](https://docs.joinmastodon.org/user/profile/#attribution).

  Only posts name the account as creator. A generator page shows its
  author's README, which a preview must not credit to the project. Hugo
  alias pages (CAT-36f) are redirects and carry neither element. A
  browser fetches nothing for `rel="me"`, so the page still loads nothing
  from another origin (CAT-3).

  The handle is `params.mastodon` in `catalog/site/hugo.toml`. The
  template builds the profile URL `https://<server>/@<user>` from it,
  which holds where the server serves profiles on the handle's own
  domain. For hachyderm.io the account lookup returns
  `https://hachyderm.io/@kadethub` (checked 2026-11-12).

  - Test: `catalog/test_catalog.py` (`Site.test_fediverse_verification`;
    partial: the check on hachyderm.io runs only after the owner actions)
  - Since: #678

- CAT-58: Every post MUST have its own Open Graph image, a 1200x630 PNG
  of less than 300,000 bytes that Hugo builds from
  `catalog/site/assets/og/base.png`. `og:image`, `og:image:width`,
  `og:image:height`, `twitter:image` and the `BlogPosting` `image` MUST
  name it, and `og:image:alt` MUST contain the post's title. Other pages
  keep `og.png`.

  Hugo's `images.Text` draws the text at build time, so the build needs
  no other tool. The file name carries a hash that changes with the
  drawn text. A corrected title therefore gets a new URL, which a
  platform that caches previews by URL fetches again. The size budget is
  near the 244,751 bytes `og.png` had before the mark of CAT-61 and far
  below LinkedIn's 5 MB, the
  smallest documented limit of the platforms in use. The cards of the 23
  posts on 2026-11-12 have 41,880 to 68,853 bytes.

  `og:image:alt` is the only description a card gets on Mastodon, which
  stores it as the card's `image_description` (`preview_card.rb` in
  Mastodon v4.7.5). It reads "kadet-hub.org: <title> (tools: <tools>)",
  the text the card shows. A release post (CAT-36b) has no `tools`, so
  its card and its alt text show the title alone.

  Related: CAT-36a, CAT-51.

  - Test: `catalog/test_catalog.py` (`Site.test_post_cards`,
    `ReleaseDigest.test_posts` for a release post); manual: the Mastodon
    and LinkedIn preview of the first post after deploy
  - Since: #683

- CAT-58a: Text on the card MUST stay out of the outer 80 px. The title
  MUST take at most three lines and end in "…" when it needs more. Text
  MUST reach a contrast of at least 4.5:1 against the background.

  dev.to shows a cover at 1000x420 and cuts about 63 px from the top and
  the bottom of a 1200x630 image (Forem `editor_helper_service.rb`). X
  draws the page title in a label above the bottom edge, and Forem keeps
  the bottom 80 px of its own cards clear for it. The 80 px cover both,
  and the sides keep the same margin.

  `images.Text` wraps 20 px before the image's right edge and does not
  report overflow (`resources/images/text.go` in Hugo v0.168.0).
  `og-lines.html` therefore breaks the lines itself. It adds up the
  advance widths of the characters, read from the font's `hmtx` table
  into `assets/og/advances.json`, and starts a new line before 1030 px.
  The sum leaves out the font's kerning, which Hugo draws with, and
  glyphs that reach past their advance. On the 54 title lines of the 23
  posts on 2026-11-12 the drawn line ended between 5.0 px before and
  0.1 px after the sum, so 10 px below the 1040 px of the safe zone are
  enough. The tags take one line by the same rule.

  Mastodon scales a card down to 230,400 pixels, 640x360 at 16:9, so
  text shows at about half the size it is drawn at (`preview_card.rb`).
  The title is drawn at 64 px and keeps about 34 px there. The domain is
  drawn at 36 px and the tags at 32 px.

  The colours are tokens of the dark theme on its `--bg` `#1c1b3a`: the
  title in `--text` at 13.24:1, the tags in `--accent` at 7.56:1 and the
  domain in `--text-muted` at 9.21:1, by the WCAG formula. The tags carry
  the accent because a reader looks for a tool, and the domain is the
  same on every card. The mark keeps the favicon's colours, which the
  WCAG exception for logos covers.

  - Test: `catalog/test_catalog.py` (`Site.test_post_cards`: on every
    post's card and on a fixture title longer than three lines, the
    outer band and the rows between the third title line and the tags
    are background; the colours in `og-card.html`;
    `Site.test_card_lines_keep_a_long_last_word`: a last line whose
    first word leaves no room for "…" keeps that word)
  - Since: #683; the Harbour colours: #710

- CAT-58b: The card MUST show nothing but the site's "K" mark, the
  domain `kadet-hub.org`, the post's title and its `tools` as hashtags.

  The mark is the one of `static/favicon.svg` (CAT-61). `base.png` holds
  it at four times that size, 64 px at (80, 80) on `--bg`, rasterised
  from the favicon's SVG; the base image of #683 used rsvg-convert 2.63.4.
  A tool appears as the hashtag the social posts already carry, in the
  card's font.

  Third-party logos are left out. No mark owner checked on 2026-11-12
  grants an unaffiliated project the use of its logo on an editorial
  social card. The Linux Foundation guidelines that cover the CNCF
  artwork allow fair use of word marks only
  ([Linux Foundation](https://www.linuxfoundation.org/legal/trademark-usage)).
  HashiCorp, Docker and AWS restrict logos to approved or plain-text use
  ([HashiCorp](https://www.hashicorp.com/en/trademark-policy),
  [Docker](https://www.docker.com/legal/trademark-guidelines/),
  [AWS](https://aws.amazon.com/trademark-guidelines/)). Kapitan's
  repository has no logo policy, and section 6 of its Apache 2.0 license
  grants no rights to trademarks. Since the card admits no third-party
  mark, there is no list of permitted marks. The owner also ruled out
  generated imagery.

  The font is Noto Sans Bold 2.015, the unhinted TTF of the release
  `NotoSans-v2.015` of notofonts/latin-greek-cyrillic, in
  `catalog/site/assets/og/`. It is licensed under the SIL Open Font
  License 1.1, which allows redistribution with the license text, and
  `OFL.txt` next to the font holds that text. The font declares no
  Reserved Font Name. Hugo reads it at build time and does not publish
  it. The site's own fonts are Sora and Manrope (CAT-60), which the card
  does not use.

  - Test: manual: review of `base.png` and `og-card.html` in the merge
    request
  - Since: #683; the mark of CAT-61: #710

- CAT-45: A blog post that puts several recipes or generators together
  into one use case, backed by a project in kadet-hub/examples, MUST name
  them in a front matter field `stack`. The listings of CAT-46 and CAT-48
  MUST be built from that field alone.

  Such a stack post walks through one project, such as Open WebUI with
  SearXNG, whose `check` script deploys it on kind. The field holds what
  the project pins, including a generator that comes only with a recipe:

  ```yaml
  stack:
    recipes: [open-webui, ollama, searxng, valkey]
    generators: [kubernetes]
    example: open-webui-searxng
  ```

  `recipes` are names of recipe pages (CAT-37c), `generators` names of
  generators in the index, and `example` the project's folder in
  kadet-hub/examples. Either list may be left out. The post is the only
  place that names its parts, so a new stack is one block in the pull
  request that adds the post. A data file next to the posts was
  considered; it would name every post a second time. A stack shows from
  its post's date, because Hugo leaves a future-dated post out of the
  build (CAT-36a).

  - Test: `catalog/test_catalog.py` (`Stacks.test_stacks_page`, `Stacks.test_queued_stack_posts`)
  - Since: #546

- CAT-46: The site MUST have a page at `/stacks/` that lists every
  published stack post, newest first, with its title linked to the post,
  its description, its recipes and generators each linked to its page,
  and a link to its folder in kadet-hub/examples.

  A generator the index does not list has no page, so its name shows
  without a link, as a prerequisite without a page does on a recipe page
  (CAT-37c). The release build's index lists every generator the posts
  name. Without a published stack post the page says so.

  - Test: `catalog/test_catalog.py` (`Stacks.test_stacks_page`)
  - Since: #546

- CAT-47: The site navigation MUST link `/stacks/` after "Recipes", and
  `/llms.txt` (CAT-16) MUST link it under "Using generators".

  - Test: `catalog/test_catalog.py` (`Site.test_stacks_linked`)
  - Since: #546

- CAT-48: Every recipe page and every generator page MUST have a section
  "Used in stacks" that links each published stack post naming it, newest
  first, and MUST NOT have the section when none does.

  On a recipe page the section comes before "Versions". On a generator
  page it follows the README in the same column, and the "On this page"
  list of CAT-19 links it between README and Versions. The Markdown
  variants (CAT-28, CAT-37b) do not carry it.

  - Test: `catalog/test_catalog.py` (`Stacks.test_used_in_stacks`)
  - Since: #546

- CAT-49: The build MUST fail when a published stack post names a recipe
  without a page at `/recipes/<name>/` or names no `example`.

  Recipe pages are content pages, so the check runs the same offline and
  in the release. A failed build stops the release's catalog job before
  the Pages upload and the previous site stays live, as with CAT-37a.
  Posts are usually merged days before their date, and the release build
  would meet a wrong name only on the morning the post goes live. The
  test therefore builds the site with Hugo's `--buildFuture`, which checks
  queued posts in the pull request that adds them, and checks every
  generator a stack post names against the entries in `generators/`. The
  build does not check generators, because their pages come from the
  index, and the fixture indexes of the tests leave most of them out.

  - Test: `catalog/test_catalog.py` (`Stacks.test_unknown_recipe_fails_the_build`, `Stacks.test_queued_stack_posts`)
  - Since: #546

- CAT-50: The build MUST fail when a published stack post's `example` is
  not one folder name of lowercase letters, digits and single hyphens.
  Every committed stack post MUST link
  `https://github.com/kadet-hub/examples/tree/main/<example>` in its text.

  The project link on `/stacks/` is built from `example`, and the registry
  has no list of the folders in kadet-hub/examples. A wrong name would
  give a link to a 404 with a green build. The format catches another
  casing, a trailing slash and a path. A misspelling passes the format,
  so `Stacks.test_queued_stack_posts` compares `example` with the
  project link the post's text already carries. A name misspelled the
  same way in both places still passes. Checking the folder itself needs
  the examples repository, which the offline build and tests do not
  have.

  - Test: `catalog/test_catalog.py` (`Stacks.test_unknown_recipe_fails_the_build`, `Stacks.test_queued_stack_posts`)
  - Since: #561

- CAT-51: Every post under `catalog/site/content/blog/` MUST have a front
  matter field `tools` with one to three entries, on one line as in
  `tools: [ArgoCD, kind, Helm]`. An entry MUST consist of letters and
  digits only and MUST NOT be Kapitan in any casing.

  kadet-hub/outreach posts each entry as a hashtag, after the two it
  always sets, #KadetHub and #Kapitan, and takes at most three. An entry
  is therefore the tool's hashtag without the `#`. It has no hyphen and
  keeps the tool's own casing, or CamelCase where that reads better, as
  in `kind`, `CertManager` and `OAuth2Proxy`. The entries are the tools
  the post is most about that a Helm, Kustomize or Kubernetes user would
  follow. Subjects such as security belong in `topics` (CAT-36a). The
  weekly release posts of CAT-36b come from the content adapter and have
  no `tools`.

  - Test: `catalog/test_catalog.py` (`Site.test_blog_tools`; partial:
    which tools a post is most about is a review question)
  - Since: #659

- CAT-52: Every entry of the blog feed (CAT-36) MUST carry one
  `<category term="<tool>"/>` per entry of its post's `tools`, in the
  order of the field.

  The feed is Atom, which names a category by its `term` attribute
  (RFC 4287, section 4.2.2). kadet-hub/outreach reads the posts from the
  feed alone. A post without `tools`, such as a release post, has no
  category.

  - Test: `catalog/test_catalog.py` (`Site.test_blog_tools`; partial:
    the posts the test build publishes on the day it runs)
  - Since: #659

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

  "Use" points to `docs/consumers.md` on GitHub, which starts with the
  consumer workflow. The quickstart comes before it because it ends with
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

## Visual identity

The site still wears the look it started with: the system font stack, an
indigo accent (`--accent`, `#3346d3` in light), card tiles coloured by a
hash of the generator's name and a white K on a blue square as its mark
(`static/favicon.svg`). Nothing in it refers to Kapitan or to kadet, and
the section on how a version gets listed, the reason to take a generator
from here, sits below the card grid.

The redesign takes its motif from Kapitan's own wording. Kapitan is the
word for captain in several Slavic languages, and kapitan.dev names its
site "Kapitan: Keep your ship together" (`og:site_name`, checked
2026-11-21). A kadet module is then the cadet, and kadet-hub the harbour
where cadets are checked, signed and handed out.

The direction is "Harbour". The operator chose it on 2026-11-21 from six
mockups and approved its look on 2026-11-22 on a rendered preview of real
pages. It replaces "Chart Room", merged on 2026-11-21 with #703 and built
in #705 and #706; the table of directions below holds the reason. The
preview build is not part of the repository. The reference files in
[harbour/](harbour/README.md) are drawn from it, and this spec states
the look it showed. A requirement marked not implemented binds the
implementation whether the preview met it or not.

The light theme has a cool near-white ground, white surfaces and navy
text, with no beige and no graticule. Indigo is the main hue: links, the
selected station, the kubernetes container and what it writes. Teal is
the second: the terraform-aws container and what it writes, the Recipes
tile, the values the live edit changes, the signal after a passed check
and an attested result in a diagram. Orange marks kadet-hub's check: the
customs gate, its scan, its seals and its signal before the check, and
the sealed containers of the catalog's and the generator page's spot
drawings. Besides it, orange marks only a page's primary button, the
failure paths of the diagrams (CAT-35a) and small accents in the other
spot drawings, at most one per drawing (CAT-73j). Its darker
shades are the text of the "kadet-hub" chip and the focus ring. Light is
the default polarity because adults with normal vision read dark text
on a light ground slightly but reliably better, more so at small sizes
(NN/g, reporting the measurements of Piepenbrock et al. 2013 and 2014).
The dark theme stays, as the operator decided on 2026-11-21, and follows
`prefers-color-scheme` and the toggle. It is the same harbour at night:
navy ground, light indigo text, dark water and land, and the objects of
the scene in their day colours.

The terminals and files of the figure (CAT-66), the target of the live
edit (CAT-68) and the code snippets of generator and recipe pages are
dark panels in both themes. A panel sets `color-scheme: dark` and
declares `color: var(--text)` and `background: var(--bg)` again. A custom
property is substituted where it is used, so the tokens resolve to their
dark values inside the panel, while an inherited `color` would keep the
light value computed on `body`. Every text on a panel then has a pair of
the dark column. Code blocks in running text stay on `--bg-subtle`.

Headings use Sora at weight 600 and body text Manrope at weight 500, both
at their normal width (CAT-60). Code and digests keep the system
monospace stack of `--mono`.

The light values are the mockup's unless the table says "derived". The
dark `--bg`, `--surface`, `--text` and `--text-muted` are the colours of
the mockup's dark panels; the other dark values are this spec's.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--bg` | `#f4f5fb` | `#1c1b3a` | page ground, the ground of a dark panel |
| `--bg-subtle` | `#e9ebfa` | `#232249` | the live edit's band, code in running text, inline code, tag pills, a diagram's cluster |
| `--surface` | `#ffffff` | `#2a2952` | cards, tiles, fields, the station panel, the scene's pills and labels, a diagram's ground |
| `--text` | `#1c1b3a` | `#e3e4fd` | text |
| `--text-muted` | `#48476b` | `#b9bdf6` | secondary text, placeholders |
| `--accent` | `#3b3fc4` | `#a5a8fa` | links, the selected station, a diagram's flow |
| `--accent-strong` | `#1c1b3a` | `#e3e4fd` | link hover |
| `--accent-bg` | `#e3e4fd` | `#2e2f6b` | the "Kapitan" chip, station numbers, the Guides tile, a diagram's nodes |
| `--on-accent` | `#ffffff` | `#1c1b3a` | text on `--accent` |
| `--teal` | `#18a999` | `#18a999` | the Recipes tile |
| `--on-teal` | `#07211d` | `#07211d` | text on `--teal` |
| `--teal-bg` | `#b9efe6` | `#0e4d45` | the values the live edit changes and a diagram's attested result, under `--text` only |
| `--teal-line` | `#118a7b` | `#2ec4b3` | the edge of a teal ground: a diagram's attested result |
| `--signal` | `#e26a1f` | `#e26a1f` | the primary button, a diagram's failure path |
| `--on-signal` | `#1c1b3a` | `#1c1b3a` | text on `--signal` |
| `--signal-text` | `#7a3208` | `#ff8a3d` | orange as text: the "kadet-hub" chip, a failure label in a diagram |
| `--signal-bg` | `#ffe3cf` | `#3a2418` | the "kadet-hub" chip, a diagram's failure node |
| `--focus` | `#bc5718` | `#ff8a3d` | focus ring; light derived from `#e26a1f` |
| `--border` | `#dfe0f2` | `#3a3970` | decorative rules, card edges, station buttons |
| `--border-strong` | `#787dc1` | `#8286cc` | field borders; light derived from `#c9cbe6` |
| `--warn`, `--warn-bg` | `#9a3412`, `#fff1e7` | `#fdba74`, `#3a2112` | failures and warnings, the current values |
| `--ok`, `--ok-bg` | `#166534`, `#e8f7ee` | `#86efac`, `#12301e` | passed checks, the current values |
| `--shadow-c` | `rgb(28 27 58 / 6%)` | `rgb(0 0 0 / 40%)` | card shadow; light derived |
| `--shadow-lift-c` | `rgb(59 63 196 / 45%)` | `rgb(0 0 0 / 50%)` | the search field, the selected station, a card under the pointer |

The grade colours of CAT-39 keep Artifact Hub's values in both themes.

The scene's tokens follow. Its ground, land and shadows change with the
theme; its objects keep their colours. Each object family has a top, a
right and a left face, as the light falls in the reference drawings,
which use no colour outside the two tables (CAT-69g). The live edit's two
island icons and the cubes of the cards take the same families.

| Token | Light | Dark | Use |
|---|---|---|---|
| `--sc-water` | `#cdd5fb` | `#232262` | the scene's ground, the head band of inner pages |
| `--sc-shallow` | `#dbe1fd` | `#2b2a72` | shallow water around the islands |
| `--sc-shade` | `#d9defb` | `#b4b3e6` | shadows, multiplied over what lies below |
| `--sc-shade-road`, `-water`, `-deck` | `#cbcff4`, `#b7c1f6`, `#b2b5f4` | `#25245f`, `#1b1a52`, `#b2b5f4` | solid shadows of parts that move, since a moving group cannot multiply over what lies below |
| `--sc-land-t`, `-r`, `-l` | `#ffffff`, `#b9bdf6`, `#9ea3f2` | `#3a3984`, `#302f70`, `#282763` | quay, yard and islands |
| `--sc-road` | `#dfe1f7` | `#2e2d6c` | the lane |
| `--sc-foam` | `#ffffff` | `#5655a8` | waves, swell, wake, routes, road markings |
| `--sc-light`, `--sc-wht-r`, `--sc-wht-l` | `#ffffff`, `#e9eafd`, `#cfd2fb` | the same | the white family: plates, the cargo list, windows, the ship's superstructure, the top container of the catalog's drawing; text on the hull and on the cargo list's head |
| `--sc-ink` | `#1c1b3a` | the same | text on plates and on the cargo list, cables, the shield's outline |
| `--sc-ind-t`, `-r`, `-l` | `#e3e4fd`, `#a5a8fa`, `#8a8ef7` | the same | the harbour office's walls, details of the ship and of the crane's trolley, containers in the inner pages' drawings |
| `--sc-kub-t`, `-r`, `-l` | `#b0b4ff`, `#5b61ea`, `#454acf` | the same | the kubernetes container, what it writes and the store on its island |
| `--sc-hull-t`, `-r`, `-l` | `#c7c9fb`, `#4347c4`, `#34379f` | the same | the ship's hull and deck, the crane, the truck's frame, the feet of the gate, the Generators tile |
| `--sc-teal-t`, `-r`, `-l` | `#b9efe6`, `#18a999`, `#118a7b` | the same | the terraform-aws container, what it writes and its island, trees, the signal after the check |
| `--sc-or-t`, `-r`, `-l` | `#ffd2b3`, `#ff8a3d`, `#e26a1f` | the same | the customs gate, the seals, the signal before the check, the lashings of the recipe drawing |

The ratios below are computed with the WCAG 2 formula from these hex
values and rounded down to two decimals, light first. Every text token
(`--text`, `--text-muted`, `--accent`, `--accent-strong`,
`--signal-text`, `--warn`, `--ok`) reaches at least 5.69:1 on every
ground of the first table (`--bg`, `--bg-subtle`, `--surface`,
`--accent-bg`, `--signal-bg`) in light, lowest `--ok` on `--accent-bg`,
and 5.16:1 in dark, lowest `--signal-text` on `--accent-bg`. The lowest
text pair of each theme is on a fill: `--on-signal` on `--signal`,
4.98:1 in both. The other fills give `--on-accent` on `--accent` 7.79:1
and 7.56:1, `--on-teal` on `--teal` 5.76:1 in both, `--text` on
`--teal-bg` 13.06:1 and 7.74:1, `--warn` on `--warn-bg` 6.60:1 and
8.85:1, and `--ok` on `--ok-bg` 6.44:1 and 10.19:1. The Generators tile
keeps `--sc-hull-r` in both themes, with `--sc-light` text at 7.15:1 and
its count in the reverse pair; the Recipes tile's count is
`--sc-teal-t` on `--on-teal`, 13.30:1.

In the scene, text stands on plates, on the hull and on pills. In both
themes `--sc-ink` reaches 16.57:1 on `--sc-light` and `--sc-light` 7.15:1
on `--sc-hull-r`. A station's pill and an island's label have `--text`
on `--surface`, 16.57:1 and 10.91:1, a label's path `--text-muted` on
`--surface`, 8.78:1 and 7.59:1, and a pill's number `--accent` on
`--accent-bg`, 6.22:1 and 5.52:1. Selected, the pill has `--on-accent`
on `--accent`, 7.79:1 and 7.56:1, and its number `--accent` on
`--surface`, 7.79:1 and 6.23:1. In a diagram on `--surface`, a failure
label in `--signal-text` reaches 9.18:1 and 5.82:1, and 7.49:1 and
6.19:1 inside its node on `--signal-bg`.

`--focus` reaches at least 3.71:1 on every ground of the first table in
light, lowest on `--accent-bg`, and 3.21:1 on `--sc-water`; in dark
5.16:1, lowest on `--accent-bg`. The mockup's ring, `#e26a1f`, reaches
2.65:1 on `--accent-bg` and 2.80:1 on `--bg-subtle`, so the light value
is that hue darkened until it holds 3.2:1 on every light ground.
`--border-strong` reaches 3.22:1 on `--bg-subtle`, 3.50:1 on `--bg` and
3.81:1 on `--surface`, the field's own fill, in light, and 4.05:1 on
`--surface`, 4.46:1 on `--bg-subtle` and 4.91:1 on `--bg` in dark; a
field inside a dark panel takes the dark values. The mockup's field
border, `#c9cbe6`, reaches 1.46:1 on `--bg`, so the light value is that
hue darkened until it holds 3.2:1 on `--bg-subtle`. The search button's
`--signal` reaches 3.32:1 on the field's `--surface` in light and 4.10:1
in dark. In a diagram on `--surface`, a flow line in `--accent` reaches
7.79:1 and 6.23:1, a failure line in `--signal` 3.32:1 and 4.10:1, and
the edge of an attested result in `--teal-line` 4.24:1 and 6.28:1. All of
these are above the 3:1 that WCAG 2.2 asks of non-text contrast.
`--border` stays below it, 1.20:1 on `--bg` in light and 1.57:1 in dark,
and marks nothing a visitor must see: the station buttons are known by
their labels.

These colours never carry text: `--signal`, which reaches 2.65:1 to
3.32:1 on the light grounds, `--focus` in light, 3.71:1 to 4.65:1,
`--border`, `--border-strong`, `--teal`, 2.92:1 on white, and
`--teal-line`, 4.24:1 on white. The `-bg` tokens, `--sc-water` and the
faces of the scene are grounds and carry text only in the pairs above.
`--accent` on `--teal-bg` would reach 4.42:1 in dark.

`--warn`, at a hue of about 15 degrees, sits next to the signal orange at
about 23. A warning therefore differs by more than its hue: it opens with
the warning icon and says in words what failed (CAT-59c). kadet-hub's
verify step is the seal with a check in the scene and the "kadet-hub"
chip, never a warning, and a diagram's failure path is dashed and
labelled as well as orange (CAT-35a).

| Direction considered | Why not |
|---|---|
| Bridge: dark first, values as cyan and amber instrument readouts, IBM Plex | The operator preferred Chart Room when comparing the mockups |
| Kilo: the yellow and blue signal flag K as the mark, flat colour blocks, Space Grotesk | Flag yellow `#FFC20E` reaches 1.6:1 on white, so it can carry no text and only grounds ink; the flag stands for the letter K, not for Kapitan |
| Chart Room: a paper ground `#f4efe4` with a graticule, navy ink, Archivo headings expanded to 125 %, a K with a cadet's chevron on an ink tile | Rejected by the operator on 2026-11-21 after seeing it rendered in #705 and #706: he disliked the beige ground and the expanded headings and called the result generic |

One implementation pull request from `main` builds this spec. #705 and
#706 are closed with a pointer to it, and their parts that still hold are
ported: the `font-src` line of the CSP, the Reference disclosure, the
`/generators/` split, the search form with its `q` handling, the guides'
links to the catalog and the test scaffolding. The operator decided both
on 2026-11-21. `release.yml` deploys every push to `main`, and
`style.css` styles every page ("Page types"), so the
one merge restyles every page type at once, with no interim state. A
revert of its commit restores the old look.

The implementation pull request changes these existing tests: the CSP
strings in `test_badge` and `test_goatcounter_counts_from_the_own_origin`;
`Playground.test_highlight_colours_reach_aa`; `Site.test_text_reaches_aa`,
which gains every text token on every ground of the first table, the
fill pairs, the scene pairs and at 3:1 `--focus` and `--border-strong`,
whose parser reads only `light-dark(#x, #y)`, so a token equal in both
themes is written `light-dark(x, x)`, and whose opacity check leaves out
`@keyframes`, where a fractional opacity is a step of an animation
(CAT-69f); `test_quickstart_linked`, which expects "Use" right after
"Quickstart" and finds "Generators" there (CAT-67c); `test_wanted_page`,
whose links of CAT-31 are no longer hero buttons; `test_diagram_svgs`,
whose diagrams take classes instead of colours (CAT-35a); and the catalog
tests that read `/`, which read `/generators/`. Four weeks before and
after the release the operator compares the weekly CAT-42 events
(`copy-fetch-inventory`, `copy-verify`) on the GoatCounter instance of
CAT-25, since `/stats/` shows no visitor numbers (CAT-33); a drop is a
reason to revisit the design, at this traffic not a measurement of it.

Related: LEG-5, CAT-2, CAT-3, CAT-9a, CAT-11b, CAT-11f, CAT-22, CAT-35a,
CAT-42, CAT-54, CAT-55, CAT-58b, CAT-64, CAT-66, CAT-67, CAT-68, CAT-73.

- CAT-59: Every colour in `static/style.css` MUST come from a custom
  property defined on `:root` with a light and a dark value.

  The theme is then one token block. Today the grade colours
  (`.grade-a` and its siblings), the `.chroma` highlight rules and the
  `.hue-*` tiles set colours in their rules. A shadow takes its colour
  from a token (`0 1px 2px var(--shadow-c)`): `light-dark()` accepts
  colours only, so the current `--shadow: light-dark(<shadow>, <shadow>)`
  is invalid and Chrome renders no card shadow in either theme (checked
  on the live site on 2026-11-21). CAT-54 still applies to the rendered
  page, which AC-50 measures on every page type.

  - Test: `catalog/test_catalog.py` (`Site.test_text_reaches_aa`: every
    token of both tables with a light and a dark value, and its pairs;
    `Site.test_colours_only_in_tokens`)
  - Since: #710

- CAT-59a: Rules outside `:root` MUST NOT set a colour literal or a named
  colour other than `transparent` and `currentColor`.

  - Test: `catalog/test_catalog.py` (`Site.test_colours_only_in_tokens`:
    no hex, `rgb()`, `hsl()` or named colour outside `:root`)
  - Since: #710

- CAT-59b: The focus ring MUST stand at least 2 px off the element it
  marks.

  `--focus` reaches only 1.39:1 on `--signal` in light and 1.41:1 in
  dark, so a ring on the edge of the primary button would vanish into
  it. With `outline-offset` of 2 px or more the ring lies on the ground
  around the element, where the pairs above hold; the search button sits
  on the field's `--surface`, 4.65:1 and 5.82:1.

  - Test: `catalog/test_catalog.py` (`Site.test_focus_ring_stands_off`:
    the `:focus-visible` rule sets `outline-offset` of 2 px, and no rule
    sets a smaller one)
  - Since: #710

- CAT-59c: Every warning MUST open with the warning icon.

  The warnings are the `.warning` lines of every page, such as
  "Yanked: …" on a generator page or the playground's notices, and the
  ones a script fills keep the icon in the markup. The icon sprite
  has no warning icon today; the implementation adds Lucide's warning
  triangle to it. Icon and words set a warning apart from the signal
  orange, which marks kadet-hub's verify step.

  - Test: `catalog/test_catalog.py`
    (`Site.test_warnings_open_with_the_icon`,
    `ListedRecipe.test_digests_and_warnings`,
    `Security.test_warnings_open_with_the_icon`: every `.warning` of the
    generator, recipe, quickstart and security pages of the fixture
    builds starts with the icon)
  - Since: #711

- CAT-60: The site's only web fonts MUST be Sora and Manrope, each
  served as one variable WOFF2 file from its own directory under
  `static/fonts/`, beside its `OFL.txt`.

  CAT-3 rules out a font host, and `font-src` falls back to
  `default-src 'none'`, which blocks fonts from the site too (CAT-60a).
  The directories are `static/fonts/sora/` and `static/fonts/manrope/`,
  since both licence files are named `OFL.txt`. Both families have a
  `wght` axis and no width axis, so no rule sets `font-stretch`. Each
  `@font-face` declares the file's weight range, 100 to 800 for Sora and
  200 to 800 for Manrope, whose default instance is its lightest weight.
  The mockup's third family, JetBrains Mono, is not shipped.

  Neither upstream repository has tags or releases (GitHub API,
  2026-11-21), so the files are cut from pinned commits:

  - Sora: `fonts/variable/Sora[wght].ttf` of sora-xor/sora-font at
    `7f9a9c5d0ccd1c099cfac420aa27133df1c5fdc4`, its latest commit
    (2022-09-05), version 2.000, 111,400 bytes, SHA-256
    `84ff7096ae3ec6c8be47d906d1a0ba4de7f2ce78c615275c77301964a316e16c`.
  - Manrope: `fonts/variable/Manrope[wght].ttf` of googlefonts/manrope at
    `468c0dbe38efa331b80bfe9448256abe27be44c3`, its latest commit
    (2026-09-14), version 4.505, 164,700 bytes, SHA-256
    `3ae11c49db0455a3cc33e37d380f20fdb8c7f8b41dc07625c177e3d87a9d6ae6`.
    `ofl/manrope/METADATA.pb` of google/fonts names this repository as
    the upstream; the earlier one, sharanda/manrope, returns 404.

  Both files have the git blob hash of the files google/fonts ships, so
  they are the same bytes. Both fonts are licensed under the SIL Open
  Font License 1.1. The `OFL.txt` at each commit names no Reserved Font
  Name after its copyright line, so a subset may keep the family name;
  the name table of each font states the same licence (name ID 13), and
  `fsType` 0 sets no embedding restriction. Each file is subset to Latin
  with fonttools' `pyftsubset`, keeping the `wght` axis. The commit, the
  SHA-256 of source and WOFF2, the command and the file size go into the
  implementation inventory of [marketplace.md](marketplace.md), as
  CAT-58b records its font. `font-display: swap` shows text in the
  fallback stack until a file arrives; a fallback `@font-face` with
  `size-adjust` per family reduces the layout shift, and the merge
  request checks the swap of the `h1` at 375 and 1440 px. In the preview
  build of 2026-11-22 the two files had 30,136 bytes (Sora) and 22,820
  bytes (Manrope).

  - Test: `catalog/test_catalog.py` (`Site.test_fonts`: every `url()`
    source of an `@font-face` is under `static/fonts/<family>/` with an
    `OFL.txt` beside it, the families are Sora and Manrope only, the
    fallback faces use `local()` only, no rule sets `font-stretch`);
    manual: the swap of the `h1` at 375 and 1440 px
  - Since: #710

- CAT-60a: The CSP MUST allow fonts with `font-src 'self'` and no other
  source.

  The fonts are files and the scene is inline SVG, so neither needs
  `data:`; the CSP gains no `data:` and no `unsafe-` source either.

  - Test: `catalog/test_catalog.py` (`Site.test_csp`: the CSP of every
    page has `font-src 'self'`, no `data:` and no `unsafe-`)
  - Since: #710

- CAT-61: The mark MUST be `static/favicon.svg`, drawn as
  `docs/specs/harbour/mark.svg`: an isometric cube in three indigo faces
  with a white K across its front, clipped to the cube's outline, without
  a tile.

  The faces are `#8a8ef7` on top, `#4347c4` left and `#5b5fe0` right, and
  the K is drawn in strokes 12 units wide. The header shows the mark as
  an `img`, which neither the page's tokens nor its theme toggle reach,
  so its colours are fixed and have to hold on both grounds. Two faces
  reach 3:1 against each: on the light `--bg` the left face 6.57:1 and
  the right 4.64:1, on the dark `--bg` the top 5.75:1 and the right
  3.28:1. The cube's outline therefore stays without a tile. CAT-58b
  found that Kapitan's repository has no logo policy and that section 6
  of its Apache 2.0 license grants no trademark rights; the Kapitan logo
  is a figure, not a letter, so a K on a cube does not imitate it. The
  scene borrows the harbour, not Kapitan's tagline or artwork (CAT-61a).

  - Test: manual: `static/favicon.svg` against
    `docs/specs/harbour/mark.svg` in the merge request
  - Since: #710

- CAT-61b: `static/apple-touch-icon.png`, `static/og.png` and the Open
  Graph base image of CAT-58b MUST be rasterised from the mark of CAT-61.

  - Test: manual: review of the three PNGs in the merge request
  - Since: #710

- CAT-61c: `static/apple-touch-icon.png` and `static/og.png` MUST have an
  opaque ground.

  The mark has no tile (CAT-61), and iOS fills the transparent parts of a
  touch icon with black. The touch icon takes the light `--bg`, and
  `og.png` the dark `--bg` of the post cards (CAT-58a).

  - Test: `catalog/test_catalog.py`
    (`Site.test_touch_icon_and_og_image_are_opaque`: neither PNG has an
    alpha channel)
  - Since: #710

- CAT-61a: The mark and the site's copy MUST NOT use Kapitan's
  artwork or its tagline, or call kadet-hub official.

  The footer keeps saying that kadet-hub is not affiliated with the
  Kapitan project.

  - Test: manual: review of the mark in the merge request, and a
    case-insensitive search of `catalog/site/` for "keep your ship" and
    "official kapitan" that finds nothing
  - Since: #710

- CAT-70: The mark MUST stay legible at 16 px.

  In a mark 86 units high, the K's strokes of 12 units are 2.23 px wide
  at 16 px, 4.47 px at 32 px and 25.12 px at 180 px, the touch icon. White
  reaches 7.15:1 on the left face and 5.05:1 on the right, and 2.87:1
  where the stem and the upper arm reach into the top face. Rendered with
  rsvg-convert 2.63.4 on 2026-11-22, the K reads at 16, 32 and 180 px.
  WCAG exempts a logo from contrast, and one SVG serves every size
  (CAT-61b), so a browser tab settles it.

  - Test: manual: the favicon at 16 and 32 px in a browser tab with light
    and dark browser chrome, and `apple-touch-icon.png` at 180 px, in the
    merge request
  - Since: #710

The code of the registry is licensed under Apache-2.0; the name, the mark
and the drawings are not (DEC-52 in [marketplace.md](marketplace.md)).
The operator took this decision on 2026-11-22 without legal review
(DEC-51). Its point for a visitor is that kadet-hub's look proves
nothing: a copy of the site can wear it, so the genuine source is named
and checked by attestation.

- CAT-78: The repository MUST hold a file `NOTICE` that excludes the name
  "kadet-hub", the mark and the drawings from the Apache-2.0 licence and
  reserves all rights to them, allowing their use only to refer to
  kadet-hub.

  The drawings are the start page's scene and the inner pages' drawings.
  The notice lists the files that hold them and the mark: the partials
  the scene's generator writes, the reference files in
  `docs/specs/harbour/`, `static/favicon.svg`,
  `static/apple-touch-icon.png`, `static/og.png` and the Open Graph base
  image.

  - Test: `catalog/test_catalog.py` (`Site.test_notice`: `NOTICE` names
    every file the scene's generator writes and every file of
    `docs/specs/harbour/` with an `.svg` extension)
  - Since: #710

- CAT-78a: The footer of every page MUST say in one sentence that the
  name, the mark and the drawings are not under the code's licence, and
  link `NOTICE`.

  - Test: `catalog/test_catalog.py` (`Site.test_notice`: the sentence
    and its link in the footer of every page of the fixture build)
  - Since: #710

- CAT-78b: The section "Verifying by hand" of `docs/consumers.md` MUST
  state that the genuine site is kadet-hub.org and the genuine artifacts
  are under `ghcr.io/kadet-hub`, checked by their attestation and not by
  the look of a page.

  The footer's "How to verify" links this section.

  - Test: `catalog/test_catalog.py` (`Site.test_notice`: the sentence in
    the section)
  - Since: #710

- CAT-78c: The imprint's sentence on the licence MUST say that the
  name, the mark and the drawings are excluded from Apache-2.0, and link
  `NOTICE`.

  Today it says that the site's texts and code are published under the
  Apache License 2.0, which without the exclusion says the opposite of
  DEC-52.

  - Test: `catalog/test_catalog.py` (`Site.test_notice`: the imprint
    page of the fixture build names the exclusion and links `NOTICE`)
  - Since: #710

- CAT-62: The section "How a version gets listed" MUST close the start
  page, after "Where to go next" (CAT-67), with its approved copy.

  The steps are what sets a listed generator apart from a chart found
  elsewhere. With the cards on the home page a visitor read them only
  after scrolling past every card; with the cards at `/generators/`
  (CAT-67a) the start page has no grid to pass, and the steps follow the
  destinations. The section keeps its `h2` with an `h3` per step and its
  links, so CAT-11b holds. The mockup does not show it, so it takes the
  type and tokens of the page and no motif of its own; Chart Room drew it
  as a route on the chart.

  CAT-62b, which #705 published for a compact row of hero buttons on
  phones, is not carried over, since the hero has no buttons (CAT-67).
  The ID stays unused.

  - Test: `catalog/test_catalog.py`
    (`Site.test_listing_steps_close_the_start_page`: `<h2 id="listing">`
    after the `h2` "Where to go next" in the HTML of `/`;
    `Site.test_headings_skip_no_level`, `test_how_kadet_hub_works`)
  - Since: #710

- CAT-62a: Below 48rem the steps of that section MUST be collapsed under
  its `h2`.

  They sit in a `details` element that `site.js` closes on narrow
  screens, the CAT-9a pattern, so without JavaScript they stay open. On a
  phone they come after the scene, five stations, the live edit and six
  tiles; collapsed, their heading tells the visitor who gets there what
  they hold.

  - Test: `catalog/test_catalog.py`
    (`Site.test_listing_steps_close_the_start_page`: the `details`
    around the steps); manual: 393 px, the steps collapsed under their
    heading
  - Since: #710

- CAT-63: The site navigation MUST link Tags, Kinds, Compatibility and
  Glossary under one disclosure "Reference" instead of one link each.

  The header has 13 links today, which CAT-9a folds into a menu below
  48rem. The four pages are reference material, so they share an entry;
  each keeps its URL (CAT-5). The disclosure is a `details` element, so
  it opens without JavaScript; `site.js` adds the closing, which its
  Escape handler today does only for the open mobile menu; CAT-63a and
  CAT-63b state its behaviour. CAT-40a and CAT-47 keep their order:
  Quickstart first, Stacks after Recipes. The operator decided this on 2026-11-21, and
  kept the generator page's order of CAT-19 the same day.

  The disclosure is named "Reference" at every width. Below 48rem it
  sits in the menu of CAT-9a like the other links, so the menu holds a
  nested disclosure that opens on a tap, with or without JavaScript, one
  tap from its links.
  CAT-9a's check of the nav then finds all 13 links, four of them inside
  the disclosure, and 14 with "Generators" of CAT-67c.

  - Test: `catalog/test_catalog.py` (`Site.test_reference_disclosure`:
    the header links and the disclosure)
  - Since: #710

- CAT-63a: The "Reference" disclosure MUST close on Escape and when focus
  leaves it.

  - Test: manual: Escape and Tab out of the open disclosure at 1440 px
  - Since: #710

- CAT-63b: The open "Reference" disclosure MUST NOT cover the element
  that has focus.

  WCAG 2.2 criterion 2.4.11 rules out a dropdown that hides the focused
  link below it.

  - Test: manual: Tab through the open disclosure and the page below it
    at 1440 px
  - Since: #710

- CAT-64: A digest in a code panel MUST show its first and last eight
  hex characters around a marked ellipsis, and keep the whole value in
  its copy text and its title.

  This covers every code panel: the figure's terminals and files, the
  live edit and the snippets of generator and recipe pages and of the
  quickstart. The middle of the digest stays in the text at no size, so
  the copy button and a selection take all 64 characters, and the
  `title` shows them.

  What is lost: a reader who compares a panel with another source by eye
  sees 16 of 64 hex characters, 64 bits. A forged digest that matches
  those 16 takes about 2^64 attempts, so the shortened form is a safer
  display than a highlighted prefix of eight characters, 32 bits; it is
  still a display and not a check. The whole digest stands once on the
  page (CAT-64a) for a reader who compares by eye, and verification is
  the command of CAT-2. A digest written by hand into the prose of a post
  or guide may be shortened the same way, since the reader copies
  nothing from it.

  - Test: `catalog/test_catalog.py` (`Site.test_digests_in_code_panels`,
    `ListedRecipe.test_digests_and_warnings`,
    `Quickstart.test_digests_in_code_panels`: every `sha256` digest of a
    code panel of the fixture builds shows eight and eight characters
    with the ellipsis mark, and its title and its text hold all 64)
  - Since: #711

- CAT-64a: A page that shows a shortened digest MUST show it whole once,
  set in two equal halves.

  The halves stand on one line where both fit and one under the other
  where they do not, and a half never breaks. On the start page the
  station Inventory lists both pins whole; on a generator page the
  version's record does.

  - Test: `catalog/test_catalog.py` (the tests of CAT-64: on each page
    of the fixture builds, every shortened digest also stands whole
    once, in an element of two halves of 32 characters)
  - Since: #711

- CAT-65: The home page hero MUST state the notice of LEG-5 in one line
  below its search, linking `TERMS.md`.

  The footer carries the notice on every page, but a visitor who decides
  from the hero whether to pin a generator does not scroll to it. The
  line repeats LEG-5's words (free of charge, as is, best effort, at the
  user's own risk) and adds no promise; TERMS.md holds the liability
  clause German law allows.

  - Test: `catalog/test_catalog.py` (`Site.test_hero_states_the_notice`:
    the line and its link inside the hero of the home page)
  - Since: #710

## Page types

The operator decided on 2026-11-21 that every page of the site follows
Harbour, not only the start page, and on 2026-11-22 that every page
gets a head band. `baseof.html` links `style.css` on every page and
`harbour.css` on the start page only (CAT-71b), and every HTML layout
of `catalog/site/layouts/` fills its `main` block (checked on main on
2026-11-21), so the tokens, the fonts and the shared
components reach every page at once.

The start page carries the scene and a hero of its own. Every other page
opens with a head band on the scene's water: its title, its lead and its
breadcrumb, and on the right a small drawing of its section, the spot
drawing. Inner pages get layout work beyond the tokens: the catalog's
cards (CAT-22), two columns of cards on the lists of guides, posts,
stacks and recipes (CAT-79), a three-step block for each version on a
generator page (CAT-74), and from 78rem a rail beside the main column
with the list "On this page" (CAT-19, CAT-75). Below the band, text and
code span the column (CAT-76). Operational pages, such
as the catalog, a generator page, the compatibility table, the kinds, a
security report and the playground, stay dense and put their task first.

The band holds what a page opened with before. Compatibility, stats,
popularity and wanted had no lead and now show their description as one.
The lead of kinds keeps its first sentence, and the rest moves below the
band. Imprint and privacy have no lead. A generator page, a recipe page,
a guide, a kind page and a tag page carry a breadcrumb back to their
list, such as "Generators / kubernetes"; no other page has one.

Each section has one motif, shared by its list and its single pages. The
table names each drawing by its name in `_partials/spot.html`, which is
also the name of its reference, `docs/specs/harbour/spot-<name>.svg`
(CAT-69g). A row can change when its drawing does not read at 184 px.

| Section | Layouts | Spot drawing | Name |
|---|---|---|---|
| Generators | `generators.html` | three containers stacked on a quay corner | `catalog` |
| Generator pages | `page.html` | one sealed container on its bearers | `generator` |
| Recipes | `recipes.html`, `chart-recipe.html` | three containers lashed into one load | `recipe` |
| Stacks | `stacks.html` | a barge with several container stacks | `barge` |
| Playground | `playground.html` | a model ship on a slipway | `basin` |
| Guides | `guides.html`, `prose.html` under `/guides/` | a lighthouse on its rock | `guide` |
| Blog | `blog.html`, `post.html` | a signal mast with flags | `mast` |
| Quickstart | `quickstart.html` | a pilot boat at a quay | `pilot` |
| Popularity and wanted | `popularity.html`, `wanted.html` | a bollard with a line | `bollard` |
| Reference and statistics | `tags.html`, `tag.html`, `kinds.html`, `kind.html`, `compatibility.html`, `glossary.html`, `stats.html`, `security.html`, `security-reports.html` | a tide gauge with a float | `gauge` |
| About | `prose.html` for `/about/`, with `spot: guide` in its front matter | a lighthouse on its rock | `guide` |
| Legal pages | `prose.html` for `/imprint/` and `/privacy/` | none | |

`generators.html` (CAT-67a) is new; the other layouts are on main.
Stacks have no single pages: `/stacks/` links each stack's blog post,
recipes, generators and example project. Use and Publish in the
navigation link `docs/consumers.md` and `docs/authors.md` on GitHub and
have no page on the site. A legal page added later, such as terms or a
page for removal requests, takes the last row. The Atom feeds,
`/llms.txt`, the Markdown variants, `badge.json` and `robots.txt` carry
no style.

Related: CAT-19, CAT-22, CAT-59, CAT-59a, CAT-60, CAT-66, CAT-69a,
CAT-69b, CAT-69h.

- CAT-71: Every page type MUST take its colours, fonts and shared
  components from `style.css`: the header, the footer, buttons, fields,
  cards, code panels and tables.

  Each component is defined once and looks the same on every page; a
  page adds layout, not colours or fonts of its own.

  - Test: `catalog/test_catalog.py` (`Site.test_one_stylesheet`: every
    HTML page of the fixture build links `style.css` first, and only the
    start page links a second stylesheet, `harbour.css` of CAT-71b);
    manual: AC-50
  - Since: #711; the second stylesheet: this change

- CAT-71a: `style.css` MUST NOT keep a style of Chart Room or of the
  look before the redesign.

  The check looks for what each left behind: Archivo, `font-stretch` and
  the graticule's `linear-gradient` from #705, the `.hue-*` tiles and the
  system font stack as body font from before. A later edit that brings
  one back fails it.

  - Test: `catalog/test_catalog.py` (`Site.test_fonts`: no `Archivo`,
    `font-stretch`, `linear-gradient` or `.hue-` in the stylesheet, and
    Manrope first in the body's font stack)
  - Since: #710

- CAT-71b: The rules that only the start page's harbour figure uses MUST
  stand in `harbour.css`. The start page MUST link it after `style.css`,
  and no other page MUST link it.

  Ahrefs' Site Audit of 2026-11-29 reported `style.css` as larger than
  15 kB (CAT-11z). Its help article "CSS file size too large" names the
  limit and the report's "Compression" column, but not whether the limit
  applies to the compressed or the uncompressed file (read on
  2026-11-29). The operator decided on 2026-11-29 to split the stylesheet
  so that each file is below 15 kB compressed. Uncompressed, both stay
  above it: `style.css` alone would take four files (51,873 / 15,000,
  own calculation). That Ahrefs counts compressed bytes is not verified,
  and its next crawl of the site will show it. Own measurement of the
  published files, gzip at level 9 of Python 3.15 with zlib-ng 2.3.3:

  | File | Bytes | gzip, bytes |
  |---|---|---|
  | `style.css` before this change | 90,787 | 16,599 |
  | `style.css` | 51,873 | 10,802 |
  | `harbour.css` | 39,003 | 5,705 |

  `harbour.css` holds the figure's layout, its stations, tabs and
  terminals, the scene's labels and pins and its motion, with the
  keyframes that `catalog/harbour_scene.py` writes between two markers
  (CAT-69). The scene's colour classes and the keyframes of a seal coming
  on stay in `style.css`, because the spot drawings of the head bands
  (CAT-73e, CAT-73g) use them too, and the live edit (CAT-68) the
  colours. So do the code panels, the digests (CAT-64) and the step
  numbers and chips that the versions of a generator page share with the
  stations (CAT-74). The live edit stays in `style.css`, since moving
  the figure alone gets both files below the limit.

  The start page makes one request more, about 6 kB compressed, which
  blocks rendering as `style.css` does. Linked after `style.css`, the
  figure's rules now also follow the rules that came after them in
  `style.css`. In the fixture build of `InChrome.test_rendered_pages`,
  the computed style of every element of `/` and of its pseudo-elements
  was the same before and after the split: at 1440 and 390 px in both
  themes, without JavaScript, with reduced motion, with each of the five
  stations selected, with the whole drawing open at 390 px and in print
  (own check, this change).

  - Test: `catalog/test_catalog.py` (`Site.test_one_stylesheet`: the
    links of every page; `Harbour.test_scene_classes_have_rules`: a rule
    in `style.css` for every class of the spot drawings;
    `Harbour.test_motion_changes_transform_and_opacity_only`: keyframes
    in `style.css` for every animation it names);
    `catalog/browser.mjs` (`InChrome.test_rendered_pages`: no rule of
    `harbour.css` matches an element of the other pages it renders)
  - Since: this change

- CAT-72: The harbour scene MUST appear on the start page only.

  The scene explains the compile once. On another page it would push the
  page's task down.

  - Test: `catalog/test_catalog.py` (`Site.test_one_stylesheet`: the
    scene's partials are included by `home.html` only, and only `/` has
    a scene)
  - Since: #710

CAT-72a to CAT-72e stay unused; the spot drawings are CAT-73a to
CAT-73g and CAT-73j. CAT-73i, which a draft of this change gave a 404 page, stays
unused.

- CAT-73: Every page except the start page MUST open with the head band,
  which holds its `h1` and, where the page has them, its lead and its
  breadcrumb.

  The band stands on `--sc-water`, so a page shows at a glance that it
  belongs to the harbour of the start page.

  - Test: `catalog/test_catalog.py` (`Site.test_head_band`: a walk over
    the built fixture site finds the band with the page's `h1` on every
    HTML page but `/`)
  - Since: #711

- CAT-73a: The head band MUST carry the spot drawing of its page's row in
  the table above, and the pages of the last row none.

  - Test: `catalog/test_catalog.py` (`Site.test_head_band`: the drawing
    of each layout against the table)
  - Since: #711

- CAT-73b: A spot drawing MUST hold no text and none of the scene's
  landmarks: the office, the gate, the crane, the ship Kapitan, the truck,
  the islands and the buoy.

  A label in a drawing 184 px high would be too small to read, and the
  page's title says what the page is. A landmark would retell the scene's
  story on a page that does not tell it, so the reference pages' tide
  gauge carries a float, not a buoy. Containers, bollards, lamps and
  trees stand on any quay and recur.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`: no `text` element
    in a spot drawing); manual: the drawings beside the scene in the
    merge request
  - Since: #712

- CAT-73c: A spot drawing MUST stand whole and vertically centred in its
  band, 184 px high.

  It reaches 1rem into the band's padding, which leaves .75rem to the
  band's edge, and what moves stays within that margin, so no frame of
  its motion is clipped.

  - Test: `catalog/test_catalog.py` (`Site.test_spot_drawing_rules`: the
    rule of the drawing's height and placement); manual: every motion's
    frames at 1440 px
  - Since: #711

- CAT-73d: Below 48rem a spot drawing MUST be left out.

  A phone then shows the title and the first paragraph without
  decoration above them.

  - Test: `catalog/test_catalog.py` (`Site.test_spot_drawing_rules`: the
    rule below 48rem)
  - Since: #711

- CAT-73e: A spot drawing MUST move once when its page loads and come
  to rest 1.5 to 2.5 seconds after it, with CSS animations of `transform`
  and `opacity` only, and stay still under `prefers-reduced-motion:
  reduce`.

  Each motion starts 0.35 to 0.45 seconds after the page loads. The end
  times are those of the preview build's stylesheet, the delay plus the
  duration of its last animation:

  | Name | Motion | At rest after |
  |---|---|---|
  | `catalog` | the top container is set down, then its seal pops on | 1.85 s |
  | `generator` | a scan runs over the container, then its seal pops on | 1.85 s |
  | `recipe` | the lashings pull tight and the top container settles | 1.85 s |
  | `barge` | the barge glides in, and its wake fades | 2.35 s |
  | `basin` | the model ship slides down the slipway, and a ripple spreads | 2.05 s |
  | `guide` | the beam turns once, the light comes on and its rays show | 2.45 s |
  | `mast` | four flags are hoisted one after the other | 2.05 s |
  | `pilot` | the pilot boat casts off, and its wake churns | 2.25 s |
  | `bollard` | the line drops over the bollard and pulls tight | 1.85 s |
  | `gauge` | the float bobs once, and a ripple spreads | 2.05 s |

  None loops.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_motion_changes_transform_and_opacity_only`: the spot
    drawings' animation rules name `transform` and `opacity` only, run
    once, end by 2.5 s and sit inside `prefers-reduced-motion:
    no-preference`)
  - Since: #711

- CAT-73f: A spot drawing MUST be inline SVG marked `aria-hidden="true"`.

  It carries nothing a reader needs, so assistive technology skips it.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`:
    `aria-hidden="true"` on every spot drawing)
  - Since: #712

- CAT-73g: A spot drawing MUST meet CAT-69a, CAT-69b and CAT-69h.

  It then takes its colours from the scene's tokens through classes and
  follows the theme, under the same CSP as the scene, with ids that do
  not collide with the page's.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`,
    `Harbour.test_scene_classes_have_rules`: the checks of CAT-69a,
    CAT-69b and CAT-69h on the spot drawings)
  - Since: #711

- CAT-73h: On `/playground/` the head band MUST stand above the editor.

  The playground keeps its own layout and the site's CSP (DEC-42); the
  band adds no script.

  - Test: `catalog/test_catalog.py` (`Site.test_head_band`: the band
    before the editor in `playground.html`)
  - Since: #711

- CAT-73j: A spot drawing other than `catalog` and `generator` MUST
  have at most one orange part, and none shaped like a seal or a check
  mark.

  A part is one object, such as a line, a flag or a float, in as many
  shapes as it takes to draw. Orange in a drawing then reads as
  kadet-hub's check only in the two drawings of sealed containers. The
  accents are the lashings of `recipe`, the hull stripe of `pilot`, one
  flag of `mast`, the line of `bollard` and the top of the float of
  `gauge`; `barge`, `basin` and `guide` have none.

  - Test: `catalog/test_catalog.py` (`Harbour.test_spot_drawings`: no
    seal and no check mark in a spot drawing but `catalog` and
    `generator`); manual: the orange parts of each spot drawing, in the
    merge request
  - Since: #712

- CAT-74: Each listed version on a generator page MUST show what a
  consumer does with it as three numbered steps, Inventory, Verify and
  Checks, each marked with who acts.

  The steps take the stations of the start page: "Inventory" with the
  inventory entry is the visitor's project, "Verify" with the commands
  of CAT-2 and "Checks" with the gate's results are kadet-hub's. The
  version's record and its output diff follow the steps.

  - Test: `catalog/test_catalog.py` (`Site.test_version_steps`: the
    three steps, their order and their chips in each listed version of a
    generator page)
  - Since: #711

- CAT-75: From 78rem the list "On this page" of a recipe page and of a
  guide MUST stand beside the main column and stay in view while the
  page scrolls.

  A generator page does the same under CAT-19. Below 78rem the list is a
  disclosure above the sections.

  - Test: `catalog/test_catalog.py` (`Site.test_rail`: the rail's rules
    from 78rem and the rail in `chart-recipe.html` and `prose.html`)
  - Since: #711

- CAT-76: Below the head band, running text, code blocks and the list
  "On this page" MUST end at the right edge of their column, which is
  the band's or, where the rail of CAT-75 stands beside them, the main
  column's.

  The operator decided on 2026-11-28 that text and code align with the
  page. Until then a post at 1440 px had three right edges: the band at
  1168 px wide, the contents list and the code blocks at 832 px, the
  52rem of `.prose-page`, and the paragraphs at 575 px, 51ch of 18 px
  Manrope. Only the band, the start page and the footer keep a measure,
  56ch or about 75 characters.

  Long lines are harder to follow from one to the next, and the site no
  longer meets WCAG 2.2 success criterion 1.4.8 (AAA), which sets 80
  characters as the limit. The longest line of running text on a page,
  counted in Chrome on the fixture build of `InChrome` at 1440 px, went
  from 75 to 150 characters on a post, from 74 to 122 on a guide beside
  the rail and from 80 to 160 on the glossary. At 1024 px, with the rail
  above the text, a guide reaches 135.

  - Test: `catalog/browser.mjs` through `InChrome.test_rendered_pages`:
    on every page with a head band at 375, 1024 and 1440 px, the column,
    or the rail beside it, ends where the band does, and every block of
    text, code or contents fills its parent from the column down;
    `catalog/test_catalog.py` (`Site.test_text_spans_the_column`: no
    `max-width` on `.prose-page`, and a measure in `ch` only for the
    band, the start page and the footer)
  - Since: #711; across the column: #732

- CAT-77: The head band of a recipe page and the start page's Recipes
  tile MUST explain the word "recipe" in one maritime line.

  Recipes keep their name. The band says "A recipe is packed cargo for
  one app: inventory classes, ready to load", and the tile "Packed cargo
  for one app".

  - Test: `catalog/test_catalog.py` (`Site.test_head_band`: the line in
    the band of every recipe page and in the tile of `/`)
  - Since: #711

- CAT-79: The card lists of `/guides/`, `/blog/`, `/stacks/` and
  `/recipes/` MUST span the main column, in two columns from 64rem and in
  one column below.

  The head band above a list spans the column. A single column at
  reading width would leave a third of a wide screen empty beside it,
  while two columns show twice the cards per screen and keep the lines
  of a card short. The catalog's cards (CAT-22) fill the column
  too.

  - Test: `catalog/test_catalog.py`
    (`Site.test_card_lists_span_the_column`: the lists' rule of two
    columns from 64rem and one below, with no width limit on the lists);
    `catalog/browser.mjs` through `InChrome.test_rendered_pages`: two
    cards side by side in each of these lists at 1440 px, one at 375 px
  - Since: #711

- AC-50 (CAT-9h, CAT-54, CAT-59, CAT-71, CAT-71a, CAT-72, CAT-73,
  CAT-76, CAT-79): the implementation pull request adds a script that
  renders one page of every type above with the repository's headless
  Chrome, through playwright-core as `catalog/playground/browser.mjs`
  does, in the light and the dark theme. On each rendered page it finds
  no text below 4.5:1 against its background, and it runs the rendered
  checks that CAT-9h, CAT-76 and CAT-79 name. The pull request attaches 20 screenshots for review: the start page,
  `/generators/`, one generator page, one guide and one recipe page, each
  at 375 and 1440 px in both themes. Check: the script, run in the pull
  request; manual: the review of the screenshots.

## Start page and catalog

Until this change `/` held the hero, the catalog (search, tag filter,
sort, result line and card grid) and the steps of how a version gets
listed. Each element added above the catalog pushed its search further
down. On 2026-11-21 the operator decided to split the page: `/` becomes
a start page that shows what a generator does and where to go next, and
the catalog moves to `/generators/` with its behaviour unchanged. #706
built the split in the Chart Room look; the implementation pull request
ports it ("Visual identity"). Today's start page has 73,239 bytes, and
GitHub Pages serves it gzipped in 12,807 (measured 2026-11-21); the
implementation's merge request states the new weight with the fonts.

Related: CAT-5, CAT-6, CAT-8, CAT-11, CAT-12, CAT-26, CAT-31, CAT-38b,
CAT-62, CAT-63, CAT-65.

- CAT-67: `/` MUST be a start page with, in this order:

  1. the hero: its `h1`, a lead, the search of CAT-67b and the notice of
     CAT-65;
  2. the harbour figure (CAT-66);
  3. the live edit (CAT-68);
  4. the section "Where to go next": Generators, Recipes, Stacks,
     Playground, Quickstart and Guides, each with one line on what it
     holds and, where the index or the content gives one, its count,
     followed by "Request a generator" and "Wanted generators";
  5. the section "Selected guides" (CAT-67k);
  6. the section "How a version gets listed" (CAT-62).

  The counts come from the build. Generators counts the generators with
  a listed version (CAT-26), Recipes the recipes of the index with a
  listed version (CAT-38b), Stacks the published stack posts of
  `/stacks/` (CAT-46) and Guides the pages of `/guides/`. Playground and
  Quickstart have no count. A count of 0 is left out, because
  `/recipes/` also lists recipes the index does not list yet (CAT-37,
  CAT-38), and "0 listed" would read as an empty page.

  The destinations are tiles under the `h2` "Where to go next", and
  their names are no headings (CAT-11b). Generators, the widest, stands
  on `--sc-hull-r` in both themes with a drawing of three cargo cubes;
  Recipes on `--teal` with a drawing of three stacked containers and the
  line of CAT-77; Guides on `--accent-bg`; the others on `--surface`.

  The hero has no buttons, as in the mockup. On `/` the navigation's
  "Use" and "Publish" link `docs/consumers.md` and `docs/authors.md`
  (CAT-6), and the request form of CAT-12 and `/wanted/` of CAT-31
  follow the tiles. The mockup's `h1`, "The Helm alternative where every
  generator clears customs.", names Helm (CAT-11f) but neither Kapitan
  nor Kubernetes or Terraform, which CAT-11a asks of it; the hero keeps
  an `h1` that meets both.

  - Test: `catalog/test_catalog.py` (`Site.test_start_page`: the six
    parts in this order in the HTML of `/`, the heading, the six
    destinations and their counts against `/generators/`, `/stacks/` and
    `/guides/`, no count of 0, the two request links after the tiles)
  - Since: #710

- CAT-67k: The section "Selected guides" MUST link, by title, every
  page of `/guides/` whose front matter has `selected: true`.

  The 17 posts that moved from `/blog/` (CAT-36e) carry it. On
  2026-11-27 and 2026-11-28 Search Console's URL Inspection reported all
  17 old URLs as indexed, and of the new ones 1 as indexed, 4 as
  discovered and 12 as unknown. The links give the new URLs a path from
  the start page. Whether that gets them indexed is not known. The field
  is separate from `aliases` (CAT-36f), so a redirect does not decide
  what the start page shows.

  The 17 guides are also listed under `selected` in
  `catalog/seo_rules.json`, and the checker of CAT-11d finds a link to each
  after the `h2` "Selected guides". A guide leaves the section only after
  a pull request has removed it from that list (CI-5).

  - Test: `catalog/test_catalog.py` (`Site.test_start_page_moved_guides`);
    `catalog/seo_check.py` (`selected`), `test_seo_rules_find_violations`
  - Since: #730; `selected`: #735

- CAT-67a: The catalog of CAT-8, CAT-10, CAT-22, CAT-26, CAT-29a and
  CAT-29e MUST be at `/generators/`, with its own title and description
  (CAT-11).

  `layouts/generators.html` takes the catalog's markup from the home
  page, with the ids and data attributes `site.js` reads, and
  `content/generators.md` gives it its title and description. The
  generator pages stay at `/generators/<name>/` (CAT-5). Links that mean
  the catalog point there: the "Catalog" line of `/llms.txt` and the
  three guides that link it as `/`, `apiserver-dry-run`, `config-tools`
  and `same-app` (checked on main on 2026-11-21). In #706 the
  `/generators/*` cascade of `hugo.toml` did not reach the page itself,
  so it has no Markdown variant and no badge.

  - Test: `catalog/test_catalog.py` (`Site.test_catalog_page`, and the
    checks of CAT-8 to CAT-29e, which read `/generators/`; the "Catalog"
    line of `/llms.txt`)
  - Since: #710

- CAT-67b: The start page's search MUST submit its query with GET to
  `/generators/` as the parameter `q`.

  Without JavaScript the form still lands on `/generators/?q=…`, which
  then shows every card. The field searches generators only (CAT-29a,
  CAT-29e), so its label and placeholder promise nothing else; the
  mockup's placeholder, "Search 39 generators and 58 recipes", promises
  recipes, which `/recipes/` searches (CAT-37i). The mockup draws the
  search button in indigo; as the primary button it takes `--signal`
  ("Visual identity").

  - Test: `catalog/test_catalog.py` (`Site.test_start_page_search`: the
    form's `action`, `method` and field name); manual: "HTTPRoute"
    submitted on `/` with and without JavaScript
  - Since: #710

- CAT-67f: `/generators/` MUST put the `q` parameter into its search
  field and filter by it.

  `site.js` already reads `q` into the catalog's field and writes the
  query into the URL while a visitor types (CAT-8). The field moves with
  the catalog; the parameter stays.

  - Test: `catalog/test_catalog.py` (`Site.test_start_page_search`: the
    line of `site.js` that reads `q`); manual: as for CAT-67b
  - Since: #710

- CAT-67g: The CSP MUST allow the start page's form with
  `form-action 'self'`.

  Under the current `form-action 'none'`, Chrome blocked the submit with
  a CSP violation and the page stayed on `/` (#706, fixture build,
  2026-11-21). `'self'` admits forms that send to the site's own origin.
  The site's other forms, the version selector of CAT-34 and the
  Mastodon share of CAT-36d, cancel their submit in `site.js`.

  - Test: `catalog/test_catalog.py` (`Site.test_csp`: the CSP of every
    page; `test_badge` and `test_goatcounter_counts_from_the_own_origin`
    compare the whole CSP)
  - Since: #710

- CAT-67c: The site navigation MUST link `/generators/` as "Generators",
  right after Quickstart.

  The brand links `/`, which no longer lists generators, so the catalog
  needs an entry of its own. CAT-40a keeps Quickstart first and CAT-47
  Stacks after Recipes. The mockup's navigation has the same order but
  six of the links; the site keeps all of them and the disclosure of
  CAT-63.

  - Test: `catalog/test_catalog.py` (`Site.test_reference_disclosure`,
    `Site.test_quickstart_linked`: the link and its place in the header
    of every page)
  - Since: #710

- CAT-67d: Below 48rem each station's text MUST have above it a window
  of about 300 px into the vertical drawing that shows that station.

  #706 first left the figure out on phones to keep the search on the
  first screen; with the search in the hero (CAT-67e) the figure can
  follow it. Scaled into the 343 px column of a 375 px screen, the wide
  drawing would render its smallest labels at 3.2 px (CAT-69d). The
  vertical drawing, `docs/specs/harbour/scene-narrow.svg`, is 380 units
  wide and 1,422 high, with the office, the gate, the crane with the ship
  and the two islands one below the other. A window is 316 units high,
  300 px in the 361 px column of a 393 px screen and 285 px at 375 px.
  With the tabs, the window stands under them and the drawing moves
  behind it to the selected station; without JavaScript or with reduced
  motion, each station of the list carries its own window, drawn again
  through `<use>`. Neither the figure nor the page scrolls sideways.

  - Test: `catalog/test_catalog.py` (`Site.test_phone_windows`: the five
    windows in the static list and the rules below 48rem); manual: 393
    by 852 px, each station's window above its text, with and without
    JavaScript
  - Since: #710

- CAT-67i: A station's window MUST show that station's main object
  whole: the office, the gate, the crane, the ship and the two islands.

  In the preview build some objects reach past their window's edge; the
  implementation sets the windows so they do not.

  - Test: manual: the five windows at 393 and 375 px
  - Since: #710

- CAT-67j: Below 48rem a button "Show whole harbour" MUST open the whole
  vertical drawing, and close it again.

  Open, the button reads "Show one station" and stays in view at the
  drawing's foot.

  - Test: `catalog/test_catalog.py` (`Site.test_phone_windows`: the
    button in the markup, hidden until `site.js` shows it, and its
    `aria-expanded`); manual: 393 px, open and close
  - Since: #710

- CAT-67h: At each width at most one drawing of the scene MUST be in the
  accessibility tree.

  The stylesheet switches the drawings at 48rem: `@media (width < 48rem)`
  gives the wide drawing `display: none`, and `@media (width >= 48rem)`
  the vertical one. With `max-width: 48rem` and `min-width: 48rem` both
  rules would match at exactly 768 px and hide both; the range syntax
  leaves no width with both or neither. An element under
  `display: none` is out of the accessibility tree and the tab order. In
  the static list below 48rem the windows are copies marked
  `aria-hidden="true"` and the drawing itself is hidden, so no scene
  image is read there; the station texts carry what the drawing shows
  (CAT-69d). `site.js` marks the selected station in both drawings, so a
  resize keeps the selection.

  - Test: `catalog/test_catalog.py` (`Site.test_phone_windows`: the two
    `display: none` rules in the two range queries, both drawings
    `role="img"` with the same name, the windows `aria-hidden`); manual:
    Chrome's accessibility tree at 393 and 1440 px
  - Since: #710

- CAT-67e: The start page's search MUST stand in the hero at every
  width.

  Visitors spend 57 % of their viewing time above the fold and 74 % in
  the first two screens (NN/g, eye tracking with 120 participants and
  more than 130,000 fixations, 2018). In #706 the search followed the
  hero on phones and the figure from 48rem, so the page rendered the
  form twice, once per width, to keep the focus order with the screen.
  In the hero it has one place at every width, so one form remains, and
  the second one with its id `q-narrow` is dropped.

  - Test: `catalog/test_catalog.py` (`Site.test_start_page`,
    `Site.test_start_page_search`: one search form, inside the hero);
    manual: 393 by 852 px, the search field on the first screen
  - Since: #710

## The harbour figure

The hero says what a listed version passed, not what a generator does
for the visitor: turn a block of inventory into finished files. The
start page shows that with a real run, drawn as a harbour in isometric
view. #706 first drew three panes, inventory, generator and files, which
suggested a direct path from one to the next; its review on 2026-11-21
replaced them with the five steps of a real run. CAT-66b, which #706
published for marking the target's values in the outputs, is not
carried over: the live edit (CAT-68) shows where they land. The ID
stays unused.

The run is kadet-hub's consumer flow on the `helm-vs-terraform` example
of kadet-hub/examples, recorded on 2026-11-21 in
`catalog/site/assets/harbour/run/`; its README names the example's
commit, the index serial and the tools with their versions. The flow is
the one of the example's own `check` script and of the consumer workflow
(CON-1, CON-2): the index is verified, each pin is looked up in the
index and its attestation verified, `oras pull` fetches it by digest,
`tar` unpacks it into `lib/<name>`, and `kapitan compile` runs without
`--fetch`. Kapitan 0.36.3 verifies nothing itself, neither an
attestation nor a digest ([consumers.md](consumers.md)), so the fetch is
oras's, by digest, after the check, and Kapitan only compiles. An earlier
recording ran `gh attestation verify` and then `kapitan compile --fetch`.
Nothing bound the verified digests to the bytes Kapitan fetched, which
is the path `docs/consumers.md` warns against, so it was replaced.

The example's target `prod` takes the classes `generators` and
`uploads` and sets `bucket` and `region`. Each station has a name, a
place in the harbour and a chip that names who acts:

1. Inventory, at the harbour office, "Your project". The target, its
   classes and the two pins of `inventory/classes/generators.yml`, which
   the next stations check and fetch. The station lists both pins with
   their versions and whole digests under the line of CAT-66g, and shows
   `prod.yml` and the dependency entries of `generators.yml`.
2. Verify, at the customs gate, "kadet-hub". `gh release download`
   fetches the index of the latest release, `gh attestation verify`
   checks it, `jq` reads its serial and each pin's record, its digest
   and `yanked`, and `gh attestation verify` checks each pinned digest
   (CAT-66h).
3. Fetch, at the crane, "kadet-hub". `oras pull` fetches each artifact
   by its digest, and `tar -xf` unpacks it into `lib/kubernetes` and
   `lib/terraform-aws`. Kapitan takes no part.
4. Generators, on the ship Kapitan, "Kapitan". `kapitan compile` renders
   the inventory, then for each `kapitan.compile` entry with
   `input_type: kadet` imports the generator from `lib/` and calls its
   `main()`; kubernetes writes YAML to `manifests/`, terraform-aws JSON
   to `terraform/`. The station shows the compile's output and the two
   kadet entries of `generators.yml`.
5. Output, at the two islands, "Kapitan". The files under
   `compiled/prod/`: three manifests in `compiled/prod/manifests/shop/`,
   two Terraform JSON files and the provider lock file in
   `compiled/prod/terraform/`. The station shows the lines of
   `web-cm.yml`, `bucket-uploads.tf.json` and `providers.tf.json` that
   carry `bucket` and `region`, and links the live edit.

The session takes one pin after the other, so station 2 shows the
checks of both pins and station 3 both fetches. The figure leaves out
what the flow does not do: no kgenlib, no download cache and no schema
validation by Kapitan.

The drawing tells the same run as one story. The same two containers,
kubernetes in a strong indigo and terraform-aws in teal, travel through
all five stations, and each station's motion starts where the last one
ended. At the office a cargo list unfolds on the wall, its lines
kubernetes and terraform-aws are ticked, and a truck with both
containers, still unsealed, rolls in and stops before the gate. At the
gate a scan runs over each container, a seal pops onto each, the signal
turns from orange to teal, the barrier lifts and the truck drives
through to the crane. The crane's spreader lifts each container off the
truck and lowers it onto the ship, and the truck leaves empty. On the
ship each container lights up in turn, parcels rise and stack on deck,
the funnel smokes and the hull bobs. Then the parcels leave the stacks
and sail the routes to the two islands. The motion of each station
takes its own time: 2.2 seconds for the inventory, 2.4 for the gate,
3.45 for the crane, the longest, and about 2 for each of the last two,
whose last puff of smoke and last parcel end at 2.0 and 1.78 seconds.

Segments are the reason for the stations. Mayer's segmenting principle
(after Mayer & Chandler 2001) holds that learners understand an
animation better when they advance it in segments, and animation helped
most where complex features of the change mattered (Ploetzner et al.
2021, g = 0.65). These are learning studies with transfer tests, which
apply to a landing page by analogy; the part a visitor advances is the
free choice of stations after the play-through.

The scene has two drawings of the same harbour: the wide one from 48rem,
and below it a vertical one for the phone's windows (CAT-67d, CAT-67h).
CAT-69 to CAT-69j apply to both.

The wide drawing, `docs/specs/harbour/scene-wide.svg`, is an isometric
view on water, 1,168 by 700 units. Along the left runs the quay with its
lane, a yard of empty slots with trees behind it, and bollards and lamps
at its edge. On the quay stand the harbour office with the cargo list of
the target on its wall, under the plate "inventory/" and the head
"prod"; the orange customs gate over the lane, with the plate
"kadet-hub" on its beam, a shield with a check above it, a barrier and a
signal of two lamps; and a portal crane over the lane and the quay's
edge, its trolley and spreader on a boom that reaches over the ship. The
ship lies at the quay with its bow to the right, "Kapitan" on the hull,
a plate "lib/", a superstructure with a funnel at the stern, and on deck
the two containers, each with its plate and an orange seal, beside the
stacks of parcels they wrote. Dotted routes lead from the bow to two
islands on the right, each with a store in its cargo's colour: the
island of Kubernetes manifests and the island of Terraform JSON. Each
island has a flat label beside it in the manner of the pills, with its
name and its path, `compiled/prod/manifests/` and
`compiled/prod/terraform/`. A buoy floats in the water in front of the
ship. Five pills name the stations at their
objects: 1 Inventory at the office, 2 Verify at the gate, 3 Fetch at the
crane, 4 Generators at the ship and 5 Output on a route. The pills, the
plates, the cargo list, the hull and the islands' labels hold every
label of the drawing, and a container's plate carries its name only.

The vertical drawing, `docs/specs/harbour/scene-narrow.svg`, shows the
same harbour in pieces one below the other: the office, the gate, the
crane with the ship, where the two containers stand on one hatch, and
the two islands, which one route calls at in turn.

Both reference drawings show the finished run with no station selected:
the barrier up, the signal teal, the containers sealed on deck and the
parcels at the islands. The cargo takes the scene's indigo and teal, and
the islands are named by what they hold. CAT-58b found that the Linux
Foundation, which holds the Kubernetes marks, allows fair use of word
marks only, and that HashiCorp and AWS restrict their logos to approved
or plain-text use; blue cubes beside "Kubernetes" and purple blocks
beside "Terraform" would come close to those logos' design elements.

A reference drawing holds the literal light values of the token tables.
Where tokens share a value, the Use column decides. A shadow in
`--sc-shade` carries `style="mix-blend-mode:multiply"`, the one style a
reference file holds, since the site multiplies it over what lies below.
The
implementation draws the same shapes with classes bound to the tokens
(CAT-69a).

Related: CAT-3, CAT-9, CAT-9c, CAT-9g, CAT-9h, CAT-35a, CAT-54, CAT-55,
CAT-64, CAT-67d, CAT-67h, CON-1, CON-2.

- CAT-66: The start page MUST show the harbour figure: the five stations
  above in their order, each with its text and with the commands, output
  and file lines of the recording in `catalog/site/assets/harbour/run/`.

  A script in the repository, `catalog/harbour_figure.py`, writes the
  figure's partial `_partials/harbour.html` and the live edit's
  `_partials/live-edit.html` from the recording, by line ranges it keeps
  in one table, so every line on the page is a line of the recording.
  Between two ranges of a file the panel marks the gap, "⋯ 5 lines",
  with the number of lines left out. A file's name is the panel's title.
  Three things change how a line is shown, and the note of CAT-66o names
  them: temporary paths read `<tmp>`, a digest is shortened (CAT-64),
  and a long command is folded (CAT-66n). A terminal more than 21rem
  high scrolls inside its panel: it takes the keyboard, fades out at its
  foot, and a button there names the lines left, such as "12 more lines
  ↓".

  The station texts use the glossary's terms (CAT-13a). A station's
  chip shows "Your project" in `--text` on `--bg-subtle`, "kadet-hub" in
  `--signal-text` on `--signal-bg` and "Kapitan" in `--accent` on
  `--accent-bg`. A station's commands and files stand in dark panels
  under its text, at the station's whole width. The figure's `h2`, "One
  compile in five stations", is visually hidden.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_figure_is_written_from_the_recording`:
    `harbour_figure.py` run on the recording writes the committed
    partials; each line of a panel, unfolded and with its digests whole,
    is a line of its file in the recording, in that file's order; each
    gap's count equals the lines it leaves out; the five stations stand
    in order with their names, places and chips)
  - Since: #710

- CAT-66n: A command longer than 100 characters in a panel of CAT-9h,
  each digest counted at its shortened 24, MUST be folded at its flags:
  the command with its arguments up to the first flag or URL, then one
  line per flag with its value and one per further argument, each line
  but the last ending in a backslash.

  The 100 characters only decide which commands fold. A flag keeps its
  value on its line, however long, since a value on a line of its own
  reads as an argument; how wide a line may be is bounded once, by the
  rendered check of CAT-9h. The figure's continued lines hang four
  characters in, and the Verify panel of a generator page keeps the two
  of its command on main (CAT-2). The longest folded line of the
  recording is `--cert-identity` with the release workflow's identity,
  103 characters with its hang; the longest of the Verify panel is the
  same flag, 101 characters. A folded command still runs as typed.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_long_commands_are_folded_at_their_flags`,
    `Site.test_verify_command_is_folded_at_its_flags`: every command of
    those panels longer than 100 characters so counted is folded, each
    flag on one line with its value, and its lines joined give the
    command of the recording or of CAT-2)
  - Since: #711

- CAT-66o: The figure's note MUST name every change the panels make to
  the recorded lines.

  The note names the example and the date and Kapitan version of the
  run, and says that temporary paths read `<tmp>`, that "⋯" marks lines
  left out, that a digest shows its first and last eight characters,
  that a long command is folded at its flags, that each whole digest
  stands in station 1, and that on a narrow screen a long line continues
  indented on the next one.

  - Test: `catalog/test_catalog.py` (`Site.test_figure_texts`: the
    note's sentences in the HTML of `/`)
  - Since: #710

- CAT-66g: The station texts MUST carry the line "Recorded on <date>,
  not necessarily the latest version", with the recording's date.

  Versions rot. The example moved its kubernetes pin seven times in the
  17 days from 2026-10-22 to 2026-11-08, and index serial 147 already
  lists terraform-aws 0.1.5 next to the recorded 0.1.4. Versions and
  digests therefore appear only in the station texts, rendered from the
  recording, and never in the drawings (CAT-69c).

  - Test: `catalog/test_catalog.py` (`Site.test_figure_texts`: the line
    with the recording's date in the HTML of `/`)
  - Since: #710

- CAT-66f: The catalog build MUST fail when the index lists a version the
  recording pins as yanked or with advisories, or does not list it.

  A recording stays valid while its versions are only old (CAT-66g). It
  is recorded again when one of its pins becomes unsafe to show, and the
  figure follows it in the same merge request. The release's catalog job
  compares the two pins of `run/inventory/classes/generators.yml` with
  the index it builds from, so a yank or a non-empty `advisories` stops
  the deploy and the previous site stays live, as for the findings of
  CAT-11d. A pin the index no longer names, after a rename or a removal,
  stops it too. The release sets `CATALOG_RECORDED_PINS=required` for
  that part, because the fixture indexes of tests and previews do not
  carry the recorded pins. A version bump alone needs no new recording.

  - Test: `catalog/test_catalog.py`
    (`Site.test_unsafe_recorded_pin_stops_the_build`: a fixture index
    that yanks a recorded pin, and one that lists an advisory for it,
    fail the build; `Site.test_missing_recorded_pin_stops_the_build`: with
    `CATALOG_RECORDED_PINS=required`, an index without the pins fails
    the build)
  - Since: #710

- CAT-66h: Station 2 MUST state what the check proves and what it does
  not, and link "What a listing covers" in `docs/consumers.md`.

  The check proves that the release workflow of kadet-hub/registry built
  the artifact with this digest. It does not prove that a generator is
  harmless in the visitor's project, so the visitor reviews the compiled
  output before applying it. No sentence of the figure says or implies
  that Kapitan verifies anything or that the visitor's compile is
  checked.

  - Test: `catalog/test_catalog.py` (`Site.test_figure_texts`: both
    sentences and the link to `docs/consumers.md#what-a-listing-covers`
    in station 2)
  - Since: #710

- CAT-66a: With JavaScript and motion allowed, the figure MUST play its
  stations once, from the moment 90 % of the drawing is in view, each
  station for as long as its motion takes, and stop on station 5.

  The operator decided on 2026-11-21 for a start on view instead of on
  load, so a visitor who scrolls down still sees the play-through. A
  drawing taller than 90 % of the viewport starts once it fills that
  much of it. `site.js` watches the drawing with an
  `IntersectionObserver`. A station stays for 2.5, 2.8, 3.9, 2.4 and 2.4
  seconds, its motion and a short rest, from each station's `data-ms`.
  Until the run starts the scene rests on the end of station 1. All
  stations share one grid cell, so the panel keeps the height of the
  tallest and nothing below the figure moves while they change. Styles
  live in `harbour.css` (CAT-71b) and the timing in `site.js`, since
  the CSP admits no inline style or script (CAT-3).

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`, partial: the observer's
    threshold in `site.js`, the five `data-ms` and the rules of the
    playing figure); manual: the figure plays when scrolled into view at
    1440 and 393 px
  - Since: #710

- CAT-66c: While the stations play, a visible Pause control MUST stop
  them.

  The play-through takes 14.0 seconds and changes the station four
  times in its first 11.6, next to other content, so WCAG 2.2 success
  criterion 2.2.2 (Level A) asks for a way to pause it; a start on
  scrolling into view counts as automatic too. The control stands on the
  drawing's frame and reads "Play" while stopped.

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: the control in the markup,
    hidden until `site.js` shows it); manual: Pause during the
    play-through
  - Since: #710

- CAT-66i: The play-through MUST stop when focus enters the station tabs
  or the pointer moves over a station or a tab.

  The operator decided this on 2026-11-21: a visitor who reaches for a
  station wants to read it, not to see it change. A pointer that rests
  where the figure scrolls in does not count; one that moves does.

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`, partial: the `focusin` and
    `pointermove` listeners in `site.js`); manual: Tab into the stations
    and move the pointer over them during the play-through
  - Since: #710

- CAT-66d: Selecting a station MUST highlight it in the scene and show
  its text, commands and lines.

  `site.js` turns the five station buttons into the WAI-ARIA tabs
  pattern with automatic activation over the stations of CAT-66e: the
  arrow keys, Home and End move the focus, and the focused tab is the
  selected one. A tab shows the station's number, name and place; below
  48rem it shows number and name, and the place is read to assistive
  technology only. A click on a station in the drawing selects it too;
  where stations lie inside each other, as the cargo on the ship, the
  innermost one under the pointer decides. The drawing's shapes take no
  focus, since the tabs are the keyboard route, and its small pills fall
  under the exception of WCAG 2.5.8 for a function that another control
  of the page offers at 24 px or more (CAT-55).

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: the tab roles `site.js`
    sets, partial); manual: the tabs with mouse and keyboard, a click on
    each station of the drawing
  - Since: #710

- CAT-66r: Selecting a station MUST run its motion once.

  A second selection of the same station runs it again; nothing loops.

  - Test: manual: each station selected twice at 1440 px
  - Since: #710

- CAT-66p: Each station's motion MUST start where the previous
  station's motion ended.

  The truck that stops before the gate at the end of station 1 is the
  truck that drives to the gate in station 2, and so on to the parcels.

  - Test: manual: the last frame of each station against the first frame
    of the next at 1440 px, in the merge request
  - Since: #710

- CAT-66q: Selecting a station MUST show the end states of the stations
  before it and nothing of what the stations after it bring.

  Selecting station 2 after station 5 takes the parcels and the
  containers on deck away again; selecting station 5 first shows the
  ticked list, the sealed containers and the stacks of the stations
  before it.

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: the rules for `.done` and
    for the stations not yet reached); manual: the stations selected in
    the order 5, 2, 4 at 1440 px
  - Since: #710

- CAT-66l: The selected station MUST be marked by more than colour.

  The selected tab takes a bar at its foot, an `--accent` border and a
  filled number; the selected pill in the drawing fills with `--accent`,
  grows a ring and a larger dot at the end of its stem. Forced colours,
  such as Windows' contrast themes, replace the tokens and drop
  shadows, so the mark that remains is drawn as a border or a stroke,
  not as a shadow (WCAG 2.2 success criterion 1.4.1).

  - Test: `catalog/test_catalog.py`
    (`Site.test_selected_station_marked_by_more_than_colour`: the rules
    of the selected tab and pill set a border, a ring or a stroke width
    besides colour); manual: Chrome's `forced-colors: active` emulation
  - Since: #710

- CAT-66k: While the stations play, the figure MUST announce nothing
  through a live region.

  A screen reader would read a new station every few seconds over
  whatever the visitor reads. The selected tab's state (`aria-selected`)
  carries the change for a visitor who goes there.

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: no `aria-live` and no role
    `status`, `alert` or `log` in the figure's markup or in what
    `site.js` adds)
  - Since: #710

- CAT-66e: Without JavaScript and under `prefers-reduced-motion:
  reduce`, the figure MUST list all five stations in order as static
  text with their commands, next to the drawing of the finished run.

  The markup holds this list, and `site.js` builds the tabs of CAT-66d
  over it only when motion is allowed. Every part of the drawing stands
  where the run leaves it, so the drawing without motion shows the
  finished run. Below 48rem each station of the list carries its window
  (CAT-67d).

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: the five stations as an
    ordered list in the HTML of `/`, the rules under
    `prefers-reduced-motion: reduce`); manual: reduced motion and no
    JavaScript at 1440 and 393 px
  - Since: #710

- CAT-66j: Until `site.js` has built the tabs, the figure MUST show the
  static list of CAT-66e.

  The playing layout hangs on a class that `site.js` sets after it built
  the tabs, never on one that `theme.js` sets in the head. A missing or
  failing `site.js` then leaves the five stations readable instead of a
  figure laid out for a play-through that never starts.

  - Test: `catalog/test_catalog.py`
    (`Site.test_figure_plays_once_with_tabs`: the playing layout's rules
    name a class that only `site.js` sets, and `theme.js` sets none for
    the figure); manual: the start page with `site.js` blocked
  - Since: #710

- CAT-66m: In print the figure MUST show all five stations, with the
  dark panels in light colours.

  A print rule shows the static list of CAT-66e and sets the dark panels
  back to the light tokens, so a printer puts the commands on paper
  without a dark ground.

  - Test: `catalog/test_catalog.py` (`Site.test_figure_in_print`: the
    `@media print` rules); manual: Chrome's print preview of `/`
  - Since: #710

- CAT-69: The scene MUST be SVG that `catalog/harbour_scene.py` draws from
  its own geometry, inlined from the partials it writes.

  CAT-58b records that the owner ruled out generated imagery. The script
  projects boxes, slabs and lines of a small isometric world and writes
  `_partials/harbour-wide.html`, `harbour-narrow.html`,
  `harbour-crop.html` with the phone's windows, `spot.html` with the
  inner pages' drawings (CAT-73), and the keyframes that depend on the
  geometry between two markers of `harbour.css` (CAT-71b). Inline, the
  SVG sees the page's stylesheets and `data-theme`, which an SVG loaded
  through `<img>` does
  not (CAT-35a), so it follows the theme, can highlight a station and
  keeps its labels as text.

  | Illustration considered | Why not |
  |---|---|
  | A raster image from Qwen-Image-2.1-Turbo, the image model available to the operator | Its licence, the Qwen Research License Agreement released on 2026-09-20, grants use "FOR NON-COMMERCIAL PURPOSES ONLY" (section 2(a)) and defines non-commercial as "for research or evaluation purposes only" (section 1(i)), which the illustration of a published site is not (`LICENSE` of Qwen/Qwen-Image-2.1-Turbo on Hugging Face at revision `fc13ba1`, read 2026-11-21). A raster would also keep one theme and draw its labels as pixels |

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_scene_is_drawn_by_its_generator`: `harbour_scene.py`
    run in a copy of the site writes the committed partials and the
    committed block of `harbour.css`; `Site.test_figure_texts`: the scene
    is inline `svg` in the HTML of `/`)
  - Since: #710; `harbour.css`: this change

- CAT-69a: Every colour of the scene MUST come from a class of
  `style.css` or `harbour.css` (CAT-71b) bound to a token of "Visual
  identity".

  The partials carry no colour literal, and the scene follows the theme
  and the toggle. Every class of the scene carries the prefix `h-`, and
  its rules name no ancestor: the phone's windows show the vertical
  drawing again through `<use>`, and inside the tree of a `<use>` no
  selector that reaches outside it matches. A shape drawn once and used
  in several colours takes its faces from custom properties that a
  family class sets to scene tokens. Presentation attributes for
  geometry stay.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`: no `fill`,
    `stroke` or `stop-color` attribute with a colour in the partials;
    `Harbour.test_scene_classes_have_rules`: a rule in `style.css` or
    `harbour.css` for every class they use, in `style.css` for the spot
    drawings, but the motion hooks of the parts that do not move)
  - Since: #710; `harbour.css`: this change

- CAT-69b: The scene MUST contain no `<style>` element, `style`
  attribute, `<script>` element, event handler attribute or `href` to
  another document.

  The CSP (`style-src 'self'`, `script-src 'self'`) blocks the first
  four, as for the diagrams of CAT-35a; `site.js` adds the listeners.
  `<use href="#…">` points into the page and stays.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`: these constraints
    on the partials, as `test_diagram_svgs` checks the diagrams)
  - Since: #712

- CAT-69h: Every `id` inside the drawings MUST be unique on the page.

  Both drawings are inline in one page (CAT-67h), and a reference to an
  id resolves to the first element that has it. The wide drawing names
  its two containers `hw-ck` and `hw-ct`, the vertical one itself `hn`
  and its containers `hn-ck` and `hn-ct`.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_drawings_carry_no_colour_or_style`: the ids of the
    drawings; `Site.test_ids_are_unique`: no duplicate `id` in the HTML
    of `/`, `/generators/` and a generator page)
  - Since: #710

- CAT-69c: The ship MUST carry exactly the two generators the recording
  pins, each as a container labelled with its name only.

  The mockup added `certmanager` and `argocd 1.2.0`, which this run never
  fetched, and labelled the containers with versions and a shortened
  digest. Versions and digests stand only in the station texts
  (CAT-66g). The kubernetes container takes `--sc-kub`, a stronger indigo
  than the office's, and the terraform-aws container `--sc-teal`; each
  carries an orange seal from the gate on. Both are drawn once and shown
  wherever they pass.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_ship_carries_the_two_pinned_generators`: each name
    stands on its container and on the cargo list, no other generator
    name and no digit on a plate)
  - Since: #712

- CAT-69i: An object of the drawings MUST NOT overlap another against
  the isometric depth order, in any frame of any motion.

  What lies farther back is painted first: the containers hoisted off
  the truck stand behind every part of the crane, the carried ones in
  front of its far side, and what stands nearer on deck is painted later.

  - Test: manual: the frames of each station at 1440 and 393 px, in the
    merge request
  - Since: #710

- CAT-69j: The drawings MUST keep one scale: the containers have the
  same size on the truck, on the crane and on deck, the office is
  clearly larger than a container, and a loaded truck passes the gate
  with room to spare.

  A container is 132 by 50 by 46 units and drawn once (CAT-69c); the
  office stands 176 by 96 units and 92 high. The gate's posts leave at
  least 20 units beside the containers, and its beam stands 80 units over the
  lane, 22 above a loaded truck of 58. `harbour_scene.py` asserts the
  gate's clearance.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_scene_is_drawn_by_its_generator`: `harbour_scene.py`
    runs without an assertion error); manual: the frames of station 2
  - Since: #712

- CAT-69d: Every fact a label of the drawings shows MUST also stand in
  the text of its station.

  The labels are small. From 48rem the wide drawing spans the column,
  720 px at 48rem without a scrollbar and at most 1168 px, 76rem less two
  gutters of 24 px each time, so its smallest labels, the islands' paths
  at 11 units, render at 6.8 to 11 px. The vertical drawing, 380 units
  wide in a 361 px column at 393 px, renders its smallest labels at
  11.5 units at 10.9 px. Each drawing is therefore one image whose
  accessible name lists the stations, and the station texts carry what
  its labels show.

  - Test: manual: every label of both drawings against the station
    texts, in the merge request
  - Since: #710

- CAT-69e: Every label of the drawings MUST reach 4.5:1 against what it
  sits on, in both themes, with its station selected or not.

  The scene pairs of "Visual identity" cover the labels: text stands on
  plates, on the hull and on pills, never on the water. Selection changes
  only the selected pill (CAT-66l). The mockup dimmed the other stations
  with `filter: saturate(.3)` on the whole station, labels and their
  grounds included; that result depends on the browser's filter pipeline
  and cannot be computed from the tokens, so the other stations keep
  their colours.

  - Test: `catalog/test_catalog.py` (`Site.test_text_reaches_aa`: the
    scene pairs, and no `filter` and no opacity below 1 in the resting
    rules)
  - Since: #710

- CAT-69f: Every animation of the figure MUST change only `transform`
  and `opacity`.

  These two properties move nothing else on the page. A colour change on
  selection has no transition. Opacity changes only during an animation;
  at rest every text has opacity 1 (CAT-54). A moving group cannot
  multiply over what lies below it, so its shadow is a solid
  `--sc-shade-*` colour.

  - Test: `catalog/test_catalog.py`
    (`Harbour.test_motion_changes_transform_and_opacity_only`: every
    `transition` and `@keyframes` in the figure's rules names
    `transform` and `opacity` only)
  - Since: #710

- CAT-69g: The first implementation of each drawing of the scene and of
  each spot drawing MUST show the shapes, stations and labels of its
  reference in `docs/specs/harbour/`.

  The references are written from the preview build's generator in its
  finished state (`README.md` there). After the first implementation,
  `harbour_scene.py` is the source, and the references stay as the
  record of what was approved. The implementation adds
  `docs/specs/harbour/**` to the paths of `catalog-tests.yml`, since its
  tests read the references. A spot drawing that replaces one of the
  table in "Page types" gets its reference in the same merge request.

  - Test: `catalog/test_catalog.py` (`Harbour.test_references`: the
    references use only the light values of the token tables, no script,
    no `href` and no style but the shadows' blend); manual: each drawing
    in the light theme beside its reference, in the first
    implementation's merge request
  - Since: #712

## The live edit

The example sets `bucket` and `region` once, in the target, and both
generators read them, so the same values arrive in a Kubernetes
ConfigMap and in Terraform JSON. The figure shows the run as it
happened. The live edit below it lets the visitor change the two values
and see the output lines follow. The browser compiles nothing; it puts
the values into excerpts of the run's files.

Related: CAT-3, CAT-25, CAT-25a, CAT-42, CAT-54, CAT-66, CAT-67g.

- CAT-68: The start page MUST have a live edit in which the visitor sets
  `bucket` in a text field and `region` in a select of `eu-central-1`,
  `eu-west-1` and `us-east-1`, and the excerpts of
  `compiled/prod/manifests/shop/web-cm.yml`,
  `compiled/prod/terraform/bucket-uploads.tf.json` and
  `compiled/prod/terraform/providers.tf.json` show the values set.

  `harbour_figure.py` writes the target and the excerpts from the
  recording, as it writes the figure (CAT-66). The target
  stands in a dark panel as the four lines of `prod.yml`, with the two
  values as the fields, which start at the run's values,
  `example-shop-uploads-prod` and `eu-central-1`. The excerpts mark the
  changed values in `--teal-bg`: lines 3 and 4 of `web-cm.yml`, line 13
  of `bucket-uploads.tf.json` and line 4 of `providers.tf.json`. The
  mockup recasts the JSON as one line,
  `"aws_s3_bucket": {"uploads": {"bucket": …}}`, which the file does not
  have. It also fed the values into the texts of stations 1 and 5 and
  into the Terraform island's label; these keep the run's values, so the
  figure shows real lines only (CAT-66). The two excerpts' headings carry
  a cube in their cargo's colour, indigo for the Kubernetes manifests
  and teal for the Terraform JSON.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: the fields
    and the three options, the four marked values;
    `Harbour.test_figure_is_written_from_the_recording`: the lines of
    the target and the excerpts against the recording); manual: changing
    both values at 1440 and 375 px changes the four marked values
  - Since: #710

- CAT-68a: The live edit MUST state that the browser only substitutes
  the two values into excerpts of what Kapitan 0.36.3 rendered for the
  example.

  Otherwise a visitor who changes a value can take the excerpts for a
  compile.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: the sentence
    in the live edit)
  - Since: #710

- CAT-68b: The live edit MUST link the Playground for a real compile.

  The playground compiles in the visitor's browser with Pyodide
  (DEC-40), but none of its examples is `helm-vs-terraform` and it runs
  no reclass-rs (DEC-43). The link therefore offers a compile of an
  inventory, not of this example, which the mockup's "The real compile
  runs in the Playground" would promise.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: the link to
    `/playground/` in the live edit)
  - Since: #710

- CAT-68c: `site.js` MUST insert the values as text, never as markup.

  It sets the `textContent` of the marked spans and builds no markup
  from them (CAT-3), as the recipe finder does (CAT-37i). `region` takes
  only the three values of the select; any other value, such as one set
  in the browser's developer tools, changes nothing.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`, partial: the
    live edit's code in `site.js` writes with `textContent` and uses
    none of `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `DOMParser`
    and `createContextualFragment`)
  - Since: #710

- CAT-68d: The live edit MUST insert a `bucket` value only when it
  matches the field's `pattern`,
  `(?!(?:y|n|yes|no|on|off|true|false|null)$)[a-z][a-z0-9\-]{1,61}[a-z0-9]`.

  The value then has 3 to 63 characters, starts with a letter, holds
  only lowercase letters, digits and hyphens, does not end with a
  hyphen, and is none of YAML 1.1's reserved words. YAML reads values
  such as `123`, `2026-11-21`, `1.5`, `yes`, `off`, `true` and `null` as
  numbers, dates, booleans or null, so an excerpt with them would show a
  line no compile writes. The browser compiles a `pattern` as
  `^(?:…)$` with the `v` flag, under which a hyphen in a class needs its
  escape. Node 26 with the `v` flag accepted `abc`,
  `example-shop-uploads-prod`, `yes1` and 63 letters, and refused `ab`,
  `yes`, `off`, `123`, `2026-11-21`, `1.5`, `abc-`, `Abc`, `a.b` and 64
  letters (2026-11-21). An accepted value is also a valid general
  purpose S3 bucket name ("General purpose bucket naming rules" in the
  Amazon S3 User Guide, read 2026-11-21), except for S3's reserved
  prefixes and suffixes, which the page does not check.

  The field carries `minlength="3"`, `maxlength="63"`,
  `autocapitalize="none"`, `autocorrect="off"` and `spellcheck="false"`.
  While the value breaks the pattern, the field is marked invalid, a
  line under it states the rule, and the excerpts keep the last value
  that met it. The mockup drops other characters as they are typed and
  cuts the value at 40.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: the field's
    attributes in the HTML of `/`, and the pattern compiled with the `v`
    flag by node against the values above); manual: `yes`, `123`, `Shop`
    and `ab` leave the excerpts unchanged
  - Since: #710

- CAT-68e: The values MUST NOT leave the page.

  `site.js` stores them nowhere, neither in `localStorage`,
  `sessionStorage` nor a cookie, writes no URL, sends no request, and the
  fields carry no counter event (CAT-42). A reload shows the run's values
  again.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`, partial: the
    live edit's code in `site.js` uses no storage, no `history` or
    `location` write, and none of `fetch`, `sendBeacon`,
    `XMLHttpRequest`, `Image` and `WebSocket`, and the section has no
    `data-goatcounter-click`); manual: the network panel and the storage
    of Chrome while both values change
  - Since: #710

- CAT-68g: The live edit MUST NOT sit in a `form` element.

  Enter in a field submits its form, and under `form-action 'self'`
  (CAT-67g) a form without an `action` would send both values to the
  page's own URL as a query, into the address bar, the history and the
  counter (CAT-25a).

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: no `form`
    element around the live edit in the HTML of `/`)
  - Since: #710

- CAT-68h: The live edit MUST read no value from the URL.

  A link with chosen parameters would otherwise put a stranger's text
  into the site's own figure. The fields start at the run's values.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`, partial: the
    live edit's code in `site.js` reads neither `location` nor
    `URLSearchParams`)
  - Since: #710

- CAT-68f: Without JavaScript the live edit MUST show the run's values in
  the target and in the excerpts, without fields.

  The fields are `hidden` in the markup, and `site.js` shows them in
  place of the values, the pattern of CAT-9a. Disabled fields were the
  other option, but browsers grey the text of a disabled field, which
  WCAG exempts from contrast, so the run's values would show faded.

  - Test: `catalog/test_catalog.py` (`Site.test_live_edit`: the fields
    carry `hidden` and the values stand as text in the HTML of `/`);
    manual: no JavaScript at 375 px
  - Since: #710

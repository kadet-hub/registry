# Kapitan generator marketplace: Catalog, Start page

Status: Approved
Code: `catalog/site/layouts/`, `catalog/site/static/site.js`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the order of the start page, its search, and the live edit.

Rules from other files that apply:
- [catalog-generators.md](catalog-generators.md) CAT-8 and CAT-10 (filter and sort)
- [catalog-site.md](catalog-site.md) CAT-3 (the CSP)
- [catalog-visual-identity.md](catalog-visual-identity.md) CAT-59 (colour tokens)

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

  1. the hero: its `h1`, what the reader gets (CAT-67l), the link to
     `/try/` (CAT-85d), a line on the checks, the search of CAT-67b and
     the notice of CAT-65;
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
  "Use a generator" and "Publish a generator" link `docs/consumers.md`
  and `docs/authors.md` (CAT-6), and the request form of CAT-12 and
  `/wanted/` of CAT-31 follow the tiles. The mockup's `h1`, "The Helm alternative where every
  generator clears customs.", names Helm (CAT-11f) but neither Kapitan
  nor Kubernetes or Terraform, which CAT-11a asks of it; the hero keeps
  an `h1` that meets both.

  - Test: `catalog/test_catalog.py` (`Site.test_start_page`: the six
    parts in this order in the HTML of `/`, the heading, the six
    destinations and their counts against `/generators/`, `/stacks/` and
    `/guides/`, no count of 0, the two request links after the tiles)
  - Since: #710

- CAT-67l: The hero's first paragraph MUST say what the reader gets. The
  link to `/try/` MUST come next, before the checks a version passed.

  Until this change the hero opened with the scans, the sandbox and the
  signed artifact, and the link to the demo followed them. GOV.UK's
  content principles ask that the first two paragraphs state the most
  important information. The line on the checks names them only, and the
  section "How a version gets listed" (CAT-62) explains each. Being
  short, it keeps the search on the first screen of a phone (CAT-67e).

  - Test: `catalog/test_catalog.py` (`Site.test_start_page_lead`)
  - Since: #809

- CAT-67k: The section "Selected guides" MUST link, by title, every
  page of `/guides/` whose front matter has `selected`.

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

- CAT-67m: The selected guides MUST stand as plain lists without boxes,
  each under an `h3` with the question its guides answer.

  The value of `selected` names the question: `pick`, `start`,
  `bitnami`, `chart` or `check`. `home.html` holds the questions and
  their order. Until this change the 17 titles stood in 17 equal boxes,
  which a reader had to go through one by one. NN/g finds cards less
  scannable than lists and recommends lists for a reader who looks for
  something specific. From 64rem the groups fill two columns, read down
  the first and then down the second, which is also the order of the Tab
  key. The lists of CAT-79 keep their cards, since those show a
  description under each title.

  - Test: `catalog/test_catalog.py` (`Site.test_start_page_moved_guides`:
    the five questions, no empty group, every guide with `selected` in
    one group)
  - Since: #809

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
  Stacks after Recipes. CAT-63 says which links stand in the bar and
  which under its disclosure.

  - Test: `catalog/test_catalog.py` (`Site.test_navigation`,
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

- CAT-67n: The start page MUST fit a 320 CSS px viewport without document
  horizontal scrolling, including the hero and its search controls, both
  with normal text and at 200% text size.

  - Test: `catalog/browser.mjs` (CAT-67n)
  - Since: this change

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

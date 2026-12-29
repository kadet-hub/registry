# Kapitan generator marketplace: Catalog, Page types and layout

Status: Approved
Code: `catalog/site/layouts/`, `catalog/site/static/style.css`, `docs/specs/harbour/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the head band and spot drawings per page type, and width, wrapping, contrast and target size on every page.

Rules from other files that apply:
- [catalog-visual-identity.md](catalog-visual-identity.md) CAT-59 (colour tokens)
- [catalog-harbour-figure.md](catalog-harbour-figure.md) CAT-69a, CAT-69b and CAT-69h (drawings)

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
| Quickstart, demo | `quickstart.html`, `try.html` | a pilot boat at a quay | `pilot` |
| Popularity and wanted | `popularity.html`, `wanted.html` | a bollard with a line | `bollard` |
| Reference and statistics | `tags.html`, `tag.html`, `kinds.html`, `kind.html`, `compatibility.html`, `glossary.html`, `stats.html`, `security.html`, `security-reports.html` | a tide gauge with a float | `gauge` |
| About | `prose.html` for `/about/`, with `spot: guide` in its front matter | a lighthouse on its rock | `guide` |
| Legal pages | `prose.html` for `/imprint/` and `/privacy/` | none | |

`generators.html` (CAT-67a) is new; the other layouts are on main.
Stacks have no single pages: `/stacks/` links each stack's blog post,
recipes, generators and example project. "Use a generator" and "Publish
a generator" in the navigation link `docs/consumers.md` and
`docs/authors.md` on GitHub and have no page on the site. A legal page added later, such as terms or a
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

- AC-50 (CAT-9h, CAT-9i, CAT-54, CAT-59, CAT-67n, CAT-71, CAT-71a,
  CAT-72, CAT-73, CAT-76, CAT-79): the implementation pull request adds a script that
  renders one page of every type above with the repository's headless
  Chrome, through playwright-core as `catalog/playground/browser.mjs`
  does, in the light and the dark theme. On each rendered page it finds
  no text below 4.5:1 against its background, and it runs the rendered
  checks that CAT-9h, CAT-76 and CAT-79 name. At 320, 375, 768 and 1440 px
  the script checks that the start page and its search fit the viewport,
  including at 320 px with 200% text size. On narrow screens it checks the
  closed menu's tab order, focus in the open menu and Escape closing More
  before the outer menu. The pull request attaches 20 screenshots for review: the start page,
  `/generators/`, one generator page, one guide and one recipe page, each
  at 375 and 1440 px in both themes. Check: the script, run in the pull
  request; manual: the review of the screenshots.

## Width, wrapping and contrast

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
  until its end shows. `site.js` sets the mark. The mark MUST leave the
  whole copy button visible and clickable. The panels of CAT-9h fit
  their boxes instead.

  - Test: `catalog/test_catalog.py`
    (`Site.test_code_keeps_its_lines_from_48rem`: `pre` keeps
    `white-space: pre` from 48rem, and `site.js` marks a `pre` wider
    than its box), `catalog/browser.mjs` through `InChrome.test_rendered_pages`
    (the mark clears the copy button on the first command at `/try/`)
  - Since: #710; copy button clearance: https://github.com/kadet-hub/registry/pull/797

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

- CAT-9i: Opening the narrow site menu MUST move focus to its first
  link so forward keyboard navigation follows the revealed navigation.
  Escape MUST close the open More disclosure before the outer menu and
  return focus to the control that opened it. A closed menu's links MUST
  be absent from the tab order.

  - Test: `catalog/browser.mjs` (CAT-9i)
  - Since: #866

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

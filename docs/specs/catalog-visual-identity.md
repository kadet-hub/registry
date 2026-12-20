# Kapitan generator marketplace: Catalog, Visual identity

Status: Approved
Code: `catalog/site/static/style.css`, `catalog/site/layouts/`, `NOTICE`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: colours, fonts, the mark, the licence of the name, navigation and code panels.

Rules from other files that apply:
- [catalog-page-types.md](catalog-page-types.md) CAT-54 (contrast)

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

- CAT-63: The site navigation MUST show Quickstart, Generators, Recipes,
  Stacks and Guides, and link Playground, Blog, "Use a generator",
  "Publish a generator", Tags, Kinds, Compatibility, Glossary and GitHub
  under one disclosure "More".

  Until this change the bar had eleven entries of equal weight, with the
  four reference pages under a disclosure "Reference" (decided on
  2026-11-21). The five that stay are the way in and the four kinds of
  content. The start page also links Playground in a tile and in the live
  edit, the two documents in its text, and every footer links the
  repository (CAT-57). Every page keeps its URL (CAT-5) and its link in
  the HTML of every page.

  The bar keeps its main entries in view because a menu behind one button
  is used less. NN/g measured 179 people on six sites in 2016: on a
  desktop they used a fully hidden navigation in 27 % of the cases, one
  with some links in view in 50 % and a fully visible one in 48 %.

  The disclosure is a `details` element, so it opens without JavaScript;
  `site.js` adds the closing of CAT-63a. Below 48rem it sits in the menu
  of CAT-9a like the other links, one tap from its nine.

  Related: CAT-40a, CAT-47, CAT-67c (the order of the entries).

  - Test: `catalog/test_catalog.py` (`Site.test_navigation`: the header
    links and the disclosure)
  - Since: #710; "More": this change

- CAT-63a: The "More" disclosure MUST close on Escape and when focus
  leaves it.

  - Test: manual: Escape and Tab out of the open disclosure at 1440 px
  - Since: #710

- CAT-63b: The open "More" disclosure MUST NOT cover the element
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

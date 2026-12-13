# Kapitan generator marketplace: Catalog, Harbour figure

Status: Approved
Code: `catalog/harbour_figure.py`, `catalog/harbour_scene.py`, `catalog/site/static/harbour.css`, `catalog/site/assets/harbour/`, `docs/specs/harbour/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: the five stations of the start page, their play-through and the drawn scene.

Rules from other files that apply:
- [catalog-visual-identity.md](catalog-visual-identity.md) CAT-59 (colour tokens)
- [catalog-page-types.md](catalog-page-types.md) CAT-9 and CAT-9f (wrapping)
- [catalog-page-types.md](catalog-page-types.md) CAT-71b (which page loads `harbour.css`)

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

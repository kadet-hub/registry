# Kapitan generator marketplace: Catalog, Blog and stacks

Status: Approved
Code: `catalog/site/content/blog/`, `catalog/`
Verified against: main @ 970a5d4

Related: [marketplace.md](marketplace.md) holds the problem, threat model, decisions,
acceptance criteria, residual risks, open questions and the implementation inventory.

Covers: blog posts, their dates, sharing and cards, and the posts that put several recipes together.

Rules from other files that apply:
- [catalog-checks.md](catalog-checks.md) CAT-11d (what every built page must pass)
- [catalog-checks.md](catalog-checks.md) CAT-83a (raise `lastmod` when the text changes)
- [catalog-titles.md](catalog-titles.md) CAT-11n (titles of posts)

## Blog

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

## Sharing and cards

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

## Stacks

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

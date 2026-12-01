"""Check every HTML page of a built catalog site against CAT-8a, CAT-11 to CAT-11c, CAT-11p to CAT-11w, CAT-11y, CAT-11z, CAT-67k and CAT-83b (CAT-11d).

Usage: seo_check.py <site dir> [--fixture]
Thresholds and per-page rules come from seo_rules.json next to this file, so a checker always runs with the rules of
its own commit (CI-5). --fixture is for a build from a test index: a link to a generator page that index does not
list is not reported. Prints one finding per line as `<requirement>: <path>: <message>` and exits 1 on any.
A Hugo alias page (a meta refresh to the page's new URL) is a redirect, not a page, and is not checked. Standard
library only.
"""
import gzip
import json
import os
import re
import sys
from datetime import UTC, datetime, timedelta
from html import unescape
from html.parser import HTMLParser
from urllib.parse import parse_qs, unquote, urljoin, urlsplit

HEADINGS = {f"h{n}": n for n in range(1, 7)}
RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "seo_rules.json")
CAPTURE = {"title": "title", "script": "ld", "pre": "pre", "p": "lead", "h1": "h1"}  # end tag -> the text it closes


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = self.description = self.canonical = self.text = self.lang = self.viewport = self.robots = None
        self.h1 = self.lead = self.pre = self.csp = None
        self.redirect = self.touch_icon = self.h2_before_pre = False
        self.headings, self.hrefs, self.ld, self.findings, self.card_links = [], [], [], [], []
        self.links, self.scripts, self.styles, self.ids = [], [], [], set()
        self.section = ""  # id of the h2 a link follows (CAT-67k)
        self.cards = 0  # ul depth inside a card list

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        rel = a.get("rel", "").split()
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and self.cards and "stretched" in a.get("class", "").split():
            self.card_links.append(a.get("href", ""))  # CAT-11y: the link of a generator card
        if "href" in a:
            self.hrefs.append(a["href"])
            if "nofollow" not in rel:  # CAT-11q: the render hooks mark README and CHANGELOG links nofollow
                self.links.append((a["href"], self.section))
        for ref in [a["src"]] if tag in ("img", "script") and "src" in a else [a["action"]] if tag == "form" and "action" in a else []:
            self.links.append((ref, self.section))
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "title" and self.title is None:
            self.title, self.text = "", "title"
        elif tag == "script" and a.get("type") == "application/ld+json":
            self.ld.append("")
            self.text = "ld"
        elif tag == "script" and "src" in a:
            self.scripts.append(a["src"])
        elif tag == "meta" and a.get("name") in ("description", "viewport", "robots"):
            setattr(self, a["name"], a.get("content", ""))
        elif tag == "meta" and a.get("http-equiv", "").lower() == "refresh":
            self.redirect = True
        elif tag == "meta" and a.get("http-equiv", "").lower() == "content-security-policy":
            self.csp = a.get("content", "")
        elif tag == "link" and "canonical" in rel:
            self.canonical = a.get("href", "")
        elif tag == "link" and "apple-touch-icon" in rel:
            self.touch_icon = True
        elif tag == "link" and "stylesheet" in rel:
            self.styles.append(a.get("href", ""))
        elif tag == "img":
            if not a.get("alt", "").strip():
                self.findings.append(("CAT-11c", f"img {a.get('src', '')} has no alt text"))
            if not (a.get("width") and a.get("height")):
                self.findings.append(("CAT-11s", f"img {a.get('src', '')} has no width and height"))
        elif tag == "pre" and self.pre is None:
            self.pre, self.text = "", "pre"
        elif tag == "p" and self.h1 is not None and self.lead is None and self.text is None:
            self.lead, self.text = "", "lead"
        elif tag == "ul" and (self.cards or "cards" in a.get("class", "").split()):
            if not self.cards and self.headings[-1:] != [2]:
                self.findings.append(("CAT-11b", "card list does not follow an h2"))
            self.cards += 1
        elif tag in HEADINGS:
            level, prev = HEADINGS[tag], (self.headings or [0])[-1]
            if level > prev + 1:
                self.findings.append(("CAT-11b", f"h{level} follows {f'h{prev}' if prev else 'no heading'}"))
            if self.cards:
                self.findings.append(("CAT-11b", f"h{level} inside a card list"))
            self.headings.append(level)
            if level == 1 and self.h1 is None:
                self.h1, self.text = "", "h1"
            elif level == 2:
                self.section = a.get("id", "")
                self.h2_before_pre |= self.pre is None and a.get("id") != "toc"  # CAT-11p: "On this page" is no section

    def handle_endtag(self, tag):
        if self.text and self.text == CAPTURE.get(tag):
            self.text = None
        elif tag == "ul" and self.cards:
            self.cards -= 1

    def handle_data(self, data):
        if self.text == "ld":
            self.ld[-1] += data
        elif self.text:
            setattr(self, self.text, getattr(self, self.text) + data)


def length(found, what, text, low, high):
    if text is None:
        found(f"no {what}")
    elif not low <= len(text) <= high:
        found(f"{what} has {len(text)} characters, not {low} to {high}: {text}")


def ld_nodes(blocks):
    for block in blocks:
        data = json.loads(block)
        yield from [data, *data.get("@graph", [])]


def ld_types(blocks):
    types = set()
    for node in ld_nodes(blocks):
        t = node.get("@type", [])
        types.update([t] if isinstance(t, str) else t)
    return types


def words(text):
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def csp_sources(csp, directive):
    for part in (csp or "").split(";"):
        name, *sources = part.split() or [""]
        if name == directive:
            return sources
    return None


def when(stamp):
    """A W3C date or date and time as an aware datetime, None for anything else."""
    try:
        found = datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return None
    return found if found.tzinfo else found.replace(tzinfo=UTC)


def published_floors(site, pages):
    """CAT-83b: page -> the newest published time the site's catalog.json has for what the page shows."""
    with open(os.path.join(site, "catalog.json"), encoding="utf-8") as f:
        catalog = json.load(f)
    floors = {}
    for kind in ("generators", "recipes"):
        for entry in catalog.get(kind) or []:
            path = f"{kind}/{entry['name']}/index.html"
            times = [t for t in (when(v.get("published")) for v in entry["versions"]) if t]
            if path in pages and times:  # a recipe in the index may have no page yet
                floors[path] = max(times)
                floors[f"{kind}/index.html"] = max(floors[path], floors.get(f"{kind}/index.html", floors[path]))
    return floors


def lastmod_findings(path, page, lastmod, floor, rules):
    """CAT-83b: what is wrong with a sitemap entry's lastmod."""
    found = when(lastmod)
    if not lastmod:
        cards = page.card_links and re.fullmatch(rules["required_with_cards"], path)
        if cards or any(re.fullmatch(p, path) for p in rules["required"]):
            yield "no lastmod in sitemap.xml"
    elif any(re.fullmatch(p, path) for p in rules["undated"]):
        yield f"lastmod {lastmod} on a page that nothing dates"
    elif found is None:
        yield f"lastmod {lastmod} is no W3C date"
    elif found > datetime.now(UTC) + timedelta(days=1):
        yield f"lastmod {lastmod} is in the future"
    elif floor and found < floor:
        yield f"lastmod {lastmod} is older than the version published at {floor.isoformat()}"
    try:
        modified = [n.get("dateModified") for n in ld_nodes(page.ld) if n.get("@type") == "TechArticle"]
    except (ValueError, AttributeError, TypeError):
        return  # CAT-11t reports it
    for day in modified:
        if day != lastmod[:10]:
            yield f"TechArticle dateModified {day} is not the day of the sitemap's lastmod {lastmod or 'none'}"


def check(site, rules=None, fixture=False):
    if rules is None:
        with open(RULES, encoding="utf-8") as f:
            rules = json.load(f)
    out = []
    pages, redirects, files = {}, set(), set()
    for root, _, names in os.walk(site):
        for name in names:
            path = os.path.relpath(os.path.join(root, name), site).replace(os.sep, "/")
            files.add(path)
            if name.endswith(".html"):
                page = Page()
                with open(os.path.join(site, path), encoding="utf-8") as f:
                    page.feed(f.read())
                page.close()
                if page.redirect:
                    redirects.add(path)
                else:
                    pages[path] = page
    if "index.html" not in pages:
        return ["CAT-11a: index.html: no home page"]
    home = pages["index.html"]
    origin = "{0.scheme}://{0.netloc}".format(urlsplit(home.canonical or ""))
    host = urlsplit(origin).hostname
    linked = {}  # CAT-11r: page -> the other pages that link it
    weight = {}  # CAT-11u: stylesheet or script -> (bytes, bytes of the fonts it loads)
    for path, page in sorted(pages.items()):
        def found(message, req="CAT-11", path=path):
            out.append(f"{req}: {path}: {message}")
        length(found, "title", page.title, *rules["title"])
        length(found, "meta description", page.description, *rules["description"])
        if page.headings.count(1) != 1:
            found(f"{page.headings.count(1)} h1, not one")
        url = urlsplit(page.canonical or "")
        here = path.removesuffix("index.html")
        if url.scheme not in ("http", "https") or not url.netloc or not url.path.endswith("/" + here):
            found(f"canonical URL {page.canonical} is not the absolute URL of this page")
        if not page.touch_icon:
            found("no apple-touch-icon link", "CAT-11c")
        for href in page.hrefs:
            link = urlsplit(href)
            if link.netloc in ("", url.netloc) and "tags" in parse_qs(link.query, keep_blank_values=True):
                found(f"internal link with ?tags=: {href}", "CAT-8a")
        for req, message in page.findings:
            found(message, req)
        if not page.lang:
            found("html has no lang", "CAT-11s")
        if "width=device-width" not in (page.viewport or "").replace(" ", ""):
            found("no viewport meta with width=device-width", "CAT-11s")
        # CAT-11q: a link to a page or file of the site resolves, with its fragment, and not to a redirect.
        readme = any(re.fullmatch(p, path) for p in rules["readme_pages"])
        for href, _ in page.links:
            link = urlsplit(urljoin(f"{origin}/{here}", href.strip()))
            if f"{link.scheme}://{link.netloc}" != origin:
                if link.hostname in (host, f"www.{host}"):  # GitHub Pages answers http and www with a 301
                    found(f"link to {href} goes through a redirect to {origin}", "CAT-11q")
                continue
            target = unquote(link.path).lstrip("/")
            if target == "" or target.endswith("/"):
                target += "index.html"
            elif target not in files and target + "/index.html" in files:
                target += "/index.html"
            fragment = unquote(link.fragment)
            if target in redirects:
                found(f"link to the redirect page {href}", "CAT-11q")
            elif target not in files:
                if not (fixture and re.fullmatch(rules["index_pages"], target)):
                    found(f"link to {href}: no such page or file", "CAT-11q")
            elif target in pages:
                if target != path:
                    linked.setdefault(target, set()).add(path)
                if fragment and fragment not in pages[target].ids and not (readme and target == path):
                    found(f"link to {href}: no id {fragment} on {target}", "CAT-11q")
        # CAT-11t: JSON-LD parses, and a page of each type carries its schema.org type.
        try:
            types = ld_types(page.ld)
            items = [(e.get("position"), e.get("url")) for n in ld_nodes(page.ld) if n.get("@type") == "ItemList"
                     for e in n.get("itemListElement", [])]
        except (ValueError, AttributeError, TypeError) as e:
            types, items = set(), None
            found(f"JSON-LD does not parse: {e}", "CAT-11a" if path == "index.html" else "CAT-11t")
        for pattern, want in rules["ld"].items():
            for t in want:
                if re.fullmatch(pattern, path) and t not in types:
                    found(f"no {t} JSON-LD", "CAT-11a" if path == "index.html" else "CAT-11t")
        # CAT-11y: ItemList JSON-LD lists the pages of the generator cards, in their order, and only on a page with cards.
        cards = list(enumerate((urljoin(f"{origin}/{here}", h) for h in page.card_links), 1))
        if items is not None and items != cards:
            found(f"ItemList JSON-LD does not list the {len(cards)} generator cards in their order ({len(items)} entries)", "CAT-11y")
        # CAT-11u: scripts, styles and fonts come from the site or an origin the rules name, and weigh within the budget.
        for kind in ("script", "style", "font"):
            allowed = {"'self'", *rules["origins"][kind]}
            sources = csp_sources(page.csp, f"{kind}-src")
            if sources is None or not set(sources) <= allowed:
                found(f"CSP {kind}-src is {' '.join(sources or ['missing'])}, not within {' '.join(sorted(allowed))}", "CAT-11u")
        loaded = {"css": 0, "js": 0, "font": 0}
        for kind, refs in (("style", page.styles), ("script", page.scripts)):
            for ref in refs:
                link = urlsplit(urljoin(f"{origin}/{here}", ref))
                if f"{link.scheme}://{link.netloc}" not in (origin, *rules["origins"][kind]):
                    found(f"{kind} from {link.scheme}://{link.netloc}", "CAT-11u")
                local = unquote(link.path).lstrip("/")
                if local not in files:
                    continue
                if local not in weight:
                    fonts = 0
                    if kind == "style":
                        with open(os.path.join(site, local), encoding="utf-8") as f:
                            css = f.read()
                        if "/*" in css:
                            out.append(f"CAT-11z: {local}: has a comment")
                        packed = len(gzip.compress(css.encode(), 9))  # Python 3.15 lowered the default to 6
                        if packed > rules["budget"]["css_gzip"]:
                            out.append(f"CAT-11u: {local}: {packed} bytes with gzip, more than the budget of {rules['budget']['css_gzip']}")
                        refs_css = set(re.findall(r"url\(\s*[\"']?([^\"')]+)", css))
                        for u in refs_css:
                            font = urlsplit(urljoin(f"{origin}/{local}", u))
                            if f"{font.scheme}://{font.netloc}" not in (origin, *rules["origins"]["font"]):
                                found(f"font from {font.scheme}://{font.netloc} in {local}", "CAT-11u")
                            elif unquote(font.path).lstrip("/") in files:
                                fonts += os.path.getsize(os.path.join(site, unquote(font.path).lstrip("/")))
                    weight[local] = (os.path.getsize(os.path.join(site, local)), fonts)
                loaded["css" if kind == "style" else "js"] += weight[local][0]
                loaded["font"] += weight[local][1]
        for kind, n in loaded.items():
            if n > rules["budget"][kind]:
                found(f"loads {n} bytes of {kind}, more than the budget of {rules['budget'][kind]}", "CAT-11u")
        # CAT-11p: the guide answers before its first section.
        want = rules["answer_first"].get(path)
        if want is not None and (page.pre is None or page.h2_before_pre or not page.pre.startswith(want)):
            found(f"no code block starting with {want.splitlines()[0]!r} before the first h2", "CAT-11p")
        # CAT-11v: the page names its primary query where a reader starts.
        query = rules["queries"].get(path)
        if query is not None and not any(words(query) <= words(t) for t in (page.title, page.h1, page.lead)):
            found(f"neither the title, the h1 nor the first paragraph after it has every word of {query!r}", "CAT-11v")
    # CAT-11w: a page the rules name in linked_twice has followed links from two other pages or more.
    for path in sorted(pages):
        n = len(linked.get(path, ()))
        if n < 2 and any(re.fullmatch(p, path) for p in rules["linked_twice"]):
            out.append(f"CAT-11w: {path}: linked from {n} other page{'' if n == 1 else 's'}, not two")
    length(lambda m: out.append(f"CAT-11a: index.html: {m}"), "title", home.title, *rules["home_title"])
    # CAT-67k: the start page's section "Selected guides" links each selected guide.
    selected = {urljoin(f"{origin}/", href) for href, section in home.links if section == "selected"}
    for guide in rules["selected"]:
        if f"{origin}/{guide}" not in selected:
            out.append(f"CAT-67k: index.html: Selected guides does not link {guide}")
    try:
        with open(os.path.join(site, "sitemap.xml"), encoding="utf-8") as f:
            xml = f.read()
        locs = sorted({unescape(loc) for loc in re.findall(r"<loc>\s*([^<]*?)\s*</loc>", xml)})
        lastmods = {unescape(loc): lastmod for loc, lastmod in
                    re.findall(r"<loc>\s*([^<]*?)\s*</loc>(?:\s*<lastmod>\s*([^<]*?)\s*</lastmod>)?", xml)}
        try:
            floors = published_floors(site, pages)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e:
            floors = {}
            out.append(f"CAT-83b: catalog.json: not read: {e}")
        for path, page in sorted(pages.items()):
            if re.fullmatch(r"generators/[^/]+/index\.html", path) and page.canonical not in locs:
                out.append(f"CAT-11: {path}: not in sitemap.xml")
        # CAT-11r: a sitemap URL is an indexable page of the build under a slug path, and another page links it.
        for loc in locs:
            u = urlsplit(loc)
            path = unquote(u.path).lstrip("/") + ("index.html" if u.path.endswith("/") else "")
            if f"{u.scheme}://{u.netloc}" != origin or path not in pages:
                out.append(f"CAT-11r: sitemap.xml: {loc} is no page of the build")
                continue
            page = pages[path]
            def found(message, path=path):
                out.append(f"CAT-11r: {path}: {message}")
            if "noindex" in (page.robots or "").lower():
                found("in sitemap.xml but noindex")
            if page.canonical != loc:
                found(f"canonical URL {page.canonical} is not its sitemap URL {loc}")
            for segment in filter(None, unquote(u.path).split("/")):
                if not re.fullmatch(rules["slug"], segment):
                    found(f"path segment {segment} is not a slug")
            if path != "index.html" and path not in linked:
                found("no other page links it")
            for message in lastmod_findings(path, page, lastmods[loc], floors.get(path), rules["lastmod"]):
                out.append(f"CAT-83b: {path}: {message}")
    except FileNotFoundError:
        out.append("CAT-11: sitemap.xml: missing")
    sitemap = urljoin(home.canonical or "", "sitemap.xml")
    try:
        with open(os.path.join(site, "robots.txt"), encoding="utf-8") as f:
            robots = f.read()
        if sitemap not in re.findall(r"(?mi)^sitemap:\s*(\S+)", robots):
            out.append(f"CAT-11: robots.txt: does not name {sitemap}")
        for rule in re.findall(r"(?mi)^disallow:[ \t]*(\S+)", robots):
            out.append(f"CAT-11r: robots.txt: Disallow: {rule}")
    except FileNotFoundError:
        out.append("CAT-11: robots.txt: missing")
    return out


if __name__ == "__main__":
    findings = check(sys.argv[1], fixture="--fixture" in sys.argv[2:])
    for line in findings:
        print(line)
    sys.exit(1 if findings else 0)

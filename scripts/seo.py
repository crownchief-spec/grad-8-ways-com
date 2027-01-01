#!/usr/bin/env python3
"""Render static SEO metadata, sharing assets, sitemap, and the page inventory."""
import argparse
import hashlib
import json
from collections import Counter
from html import escape, unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import subprocess
from urllib.parse import quote, unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "scripts/seo.config.json").read_text())
SITE = CONFIG["site"]
BRAND = CONFIG["brand"]
PAGES = CONFIG["pages"]
MAP = ROOT / "assets/data/seo-map.json"
SITEMAP = ROOT / "sitemap.xml"
HEAD = re.compile(r"<head\b[^>]*>([\s\S]*?)</head>", re.I)
SCHEMA = re.compile(r'<script\s+type=["\']application/ld\+json["\'][^>]*>([\s\S]*?)</script>', re.I)
HTML_TAG = re.compile(r"<[a-z][\w:-]*\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", re.I)
SCRIPT = re.compile(r"(<script\b[\s\S]*?</script>)", re.I)
ANALYTICS = "<!-- Analytics insertion point: configure an approved GA4, GTM or Meta Pixel ID. -->"
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


class Markup(HTMLParser):
    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.tags = []
        self.text = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs)))

    def handle_data(self, data):
        self.text.append(data)


def plain(html):
    return " ".join("".join(Markup(html).text).split())


def attributes(tag):
    return Markup(tag).tags[0]


def route(file):
    if file == "index.html":
        return "/"
    return "/" + (file[:-10] if file.endswith("/index.html") else file[:-5])


def local(value, base="/"):
    parts = urlsplit(urljoin(SITE + base, value))
    if parts.netloc == urlsplit(SITE).netloc:
        return unquote(parts.path), parts.query, unquote(parts.fragment)
    return None


def file_inventory():
    output = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT,
    )
    return set(output.decode().strip("\0").split("\0"))


def public_pages(files):
    return {f for f in files if f.endswith(".html") and not f.startswith(("components/", "templates/"))}


def url_for_file(attribute, files):
    path = attribute.lstrip("/")
    if attribute.endswith("/") and path + "index.html" in files:
        return path + "index.html"
    return next((f for f in dict.fromkeys((path, path + ".html", path + "/index.html")) if f in files), None)


def canonical_links(text, file, files):
    def replace(match):
        full = match[0]
        value = unescape(match[3])
        if value.startswith(("#", "mailto:", "tel:", "javascript:")):
            return full
        parts = local(value, route(file) if file in PAGES else "/")
        if not parts:
            return full
        path, query, fragment = parts
        target = url_for_file(path, files)
        if target not in PAGES:
            return full
        destination = PAGES[target].get("redirect") or route(target)
        dest_url = urlsplit(destination)
        new = dest_url.path + (("?" + query) if query else "")
        new_fragment = fragment or dest_url.fragment
        if new_fragment:
            new += "#" + new_fragment
        return match[1] + '"' + escape(new, quote=True) + '"'

    # Skip script contents, templates, and unrelated attributes.
    link = re.compile(r'(<a\b[^>]*?\bhref\s*=\s*)(["\'])(.*?)\2', re.I | re.S)
    pieces = SCRIPT.split(text)
    return "".join(link.sub(replace, part) if index % 2 == 0 else part
                   for index, part in enumerate(pieces))


def normalize_headings(text, file):
    if file.startswith("blog/") and file != "blog/index.html":
        names = list(re.finditer(r"<h1\b[^>]*>(.+?)</h1>", text, re.S | re.I))
        if len(names) == 2 and plain(names[0][1]) == plain(names[1][1]):
            second = names[1]
            text = text[:second.start()] + text[second.end():]
    if file.startswith("pages/work/"):
        text = text.replace("<h3>案例重點</h3>", "<h2>案例重點</h2>")
    if file == "pages/forest-graduation-photo.html":
        text = re.sub(r'(<)h3( class="forest-highlight-title">[\s\S]*?</)h3>', r'\1h2\2h2>', text)
    if not re.search(r"<h1\b", text, re.I):
        page = PAGES[file]
        label = escape(page["title"].removesuffix("｜" + BRAND))
        text = re.sub(r"<body\b[^>]*>", lambda m: m[0] + f"\n  <h1>{label}</h1>", text, count=1, flags=re.I)
    return text


def faq_questions(text, file):
    if file == "pages/service-flow-album.html":
        faq = text.split('id="faq"', maxsplit=1)[1].split("</article>", maxsplit=1)[0]
        entries = re.findall(r"<summary[^>]*>(.*?)</summary>\s*(?:<div[^>]*>\s*)?<p[^>]*>(.*?)</p>", faq, re.S)
    else:
        entries = re.findall(
            r'<h3[^>]*class=["\'][^"\']*faq-question[^"\']*["\'][^>]*>(.*?)</h3>\s*<p[^>]*>(.*?)</p>',
            text, re.S,
        )
    return [
        {"@type": "Question", "name": plain(q), "acceptedAnswer": {"@type": "Answer", "text": plain(a)}}
        for q, a in entries if plain(q) and plain(a)
    ]


def structured_data(file, page, text):
    main_title = page["title"].removesuffix("｜" + BRAND)
    canonical = SITE + page["canonical"]
    base = {
        "@context": "https://schema.org", "@type": page["schemaType"], "name": main_title,
        "description": page["description"], "url": canonical, "inLanguage": "zh-Hant",
        "isPartOf": {"@id": SITE + "/#website"} if page["schemaType"] in ("WebPage", "CollectionPage") else None,
    }
    schema = [{k: v for k, v in base.items() if v is not None}]
    if page.get("heroImage"):
        schema[0]["image"] = SITE + page["heroImage"]
    if file == "index.html":
        schema += [
            {"@context": "https://schema.org", "@type": "Organization", "@id": SITE + "/#organization", "name": BRAND,
             "legalName": CONFIG["company"], "url": SITE + "/", "logo": SITE + CONFIG["logo"],
             "contactPoint": {"@type": "ContactPoint", "telephone": "+886-911-252-302", "contactType": "customer service",
                              "areaServed": "TW", "availableLanguage": "zh-Hant"}},
            {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE + "/#website", "name": BRAND,
             "url": SITE + "/", "inLanguage": "zh-Hant", "publisher": {"@id": SITE + "/#organization"}},
        ]
    if page["schemaType"] == "Service":
        schema[0].update(serviceType=main_title, provider={"@id": SITE + "/#organization"}, areaServed="台灣")
    if page["schemaType"] in ("Article", "BlogPosting"):
        schema[0].update(headline=main_title, publisher={"@id": SITE + "/#organization"},
                         author={"@id": SITE + "/#organization"}, mainEntityOfPage=canonical)
        match = re.search(r'<time\b[^>]*datetime=["\'](\d{4}-\d{2}-\d{2})["\']', text)
        if match:
            schema[0]["datePublished"] = match[1]
        updated = re.search(r'<time\b[^>]*class="[^"]*\barticle-updated\b[^"]*"[^>]*datetime="(\d{4}-\d{2}-\d{2})"', text)
        if updated:
            schema[0]["dateModified"] = updated[1]
        byline = re.search(r'<p class="article-byline">(.*?)</p>', text)
        if byline:
            schema[0]["author"] = {"@type": "Organization", "@id": SITE + "/#organization", "name": plain(byline[1]), "url": SITE + "/"}
        schema[0]["image"] = SITE + (page.get("heroImage") or page["ogImage"])
        if page.get("heroImage"):
            schema.append({"@context": "https://schema.org", "@type": "ImageObject",
                           "contentUrl": SITE + page["heroImage"], "name": page["ogAlt"], "representativeOfPage": True})
    if file != "index.html" and not page["noindex"]:
        levels = [("首頁", "/")]
        if page.get("parent"):
            parent = page["parent"]
            label = "畢業攝影資訊分享" if parent == "/blog/" else "學校合作案例"
            levels.append((label, parent))
        levels.append((main_title, page["canonical"]))
        schema.append({"@context": "https://schema.org", "@type": "BreadcrumbList",
                       "itemListElement": [
                           {"@type": "ListItem", "position": i, "name": label, "item": SITE + relative}
                           for i, (label, relative) in enumerate(levels, 1)
                       ]})
    if page.get("faq"):
        questions = faq_questions(text, file)
        if questions:
            schema.append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": questions})
    return schema


def seo_head(old, page, dimensions, schemas):
    def keep(match):
        tag, a = attributes(match[0])
        prop = a.get("name", a.get("property", "")).lower()
        if tag == "meta" and (prop in {"description", "robots", "theme-color"} or prop.startswith(("og:", "twitter:"))):
            return ""
        if tag == "link" and a.get("rel", "").lower() in {"canonical", "icon", "shortcut icon", "apple-touch-icon", "manifest"}:
            return ""
        return match[0]

    old = SCHEMA.sub("", old)
    old = re.sub(r"<title\b[^>]*>[\s\S]*?</title>", "", old, flags=re.I)
    old = re.sub(r"<!-- Analytics insertion point:.*?-->", "", old)
    old = re.sub(r"(?m)^[ \t]*<meta\b[^>]*(?:charset|name=[\"']viewport)[^>]*>[ \t]*\n?", "", old, count=2, flags=re.I)
    parts = SCRIPT.split(old)
    rest = "".join(HTML_TAG.sub(keep, part) if i % 2 == 0 else part for i, part in enumerate(parts))
    parts = SCRIPT.split(rest)
    rest = "".join(re.sub(r"\n[ \t]*\n(?:[ \t]*\n)*", "\n", part) if i % 2 == 0 else part
                   for i, part in enumerate(parts)).strip()
    title, desc = page["title"], page["description"]
    canonical, share = SITE + page["canonical"], SITE + page["ogImage"]
    width, height, image_type = dimensions

    def tag(key, value, prop="name"):
        return f'<meta {prop}="{key}" content="{escape(str(value), quote=True)}" />'

    tags = ['<meta charset="utf-8" />', '<meta name="viewport" content="width=device-width, initial-scale=1" />',
            f"<title>{escape(title)}</title>", tag("description", desc),
            tag("robots", "noindex, nofollow" if page["noindex"] else "index, follow, max-image-preview:large"),
            tag("theme-color", CONFIG["themeColor"]),
            f'<link rel="canonical" href="{escape(canonical, quote=True)}" />',
            '<link rel="icon" href="/favicon.ico" sizes="32x32" />',
            '<link rel="icon" type="image/svg+xml" href="/favicon.svg" />',
            '<link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png" />',
            '<link rel="manifest" href="/manifest.webmanifest" />']
    tags.extend(tag("og:" + k, v, "property") for k, v in {
        "locale": "zh_TW", "type": "article" if page["schemaType"] in ("Article", "BlogPosting") else "website",
        "site_name": BRAND, "title": title, "description": desc, "url": canonical,
        "image": share, "image:width": width, "image:height": height,
        "image:type": image_type, "image:alt": page["ogAlt"],
    }.items())
    tags.extend(tag("twitter:" + k, v) for k, v in {
        "card": "summary_large_image", "title": title, "description": desc, "image": share, "image:alt": page["ogAlt"],
    }.items())
    tags.append(ANALYTICS)
    if rest:
        tags.append(rest)
    for item in schemas:
        data = json.dumps(item, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
        tags.append(f'<script type="application/ld+json">{data}</script>')
    return "<head>\n  " + "\n  ".join(tags) + "\n</head>"


def write(file, data):
    if not file.exists() or file.read_text() != data:
        file.write_text(data)


def inventory(rows):
    write(MAP, json.dumps(rows, ensure_ascii=False, indent=2) + "\n")
    keys = ["file", "route", "title", "description", "canonical", "heroImage", "ogImage", "schemaType", "noindex"]
    lines = [
        "# 畢業照網站 SEO 逐頁總表", "",
        "由 `npm run seo:build` 產生。設定與步驟見 [SEO 維護與驗收](seo-checklist.md)。", "",
        "| " + " | ".join(keys) + " |",
        "| " + " | ".join("---" for _ in keys) + " |",
    ]
    for row in rows:
        values = [str(row.get(key) or "—").replace("|", "\\|") for key in keys]
        lines.append("| " + " | ".join(values) + " |")
    write(ROOT / "seo-maintenance.md", "\n".join(lines) + "\n")
    indexable = sorted(row["canonical"] for row in rows if row["noindex"] == "no")
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<urlset xmlns="{NS}">',
             *(f"  <url><loc>{escape(url)}</loc></url>" for url in indexable), "</urlset>"]
    write(SITEMAP, "\n".join(lines) + "\n")


def redirects():
    path = ROOT / "_redirects"
    start, end = "# BEGIN SEO redirects", "# END SEO redirects"
    text = re.sub(re.escape(start) + r"[\s\S]*?" + re.escape(end), "", path.read_text()).rstrip()
    lines = [start]
    for file, page in sorted(PAGES.items()):
        if page.get("redirect"):
            for path_variant in (route(file), "/" + file):
                lines.append(f"{path_variant} {page['redirect']} 301")
    write(path, text + "\n\n" + "\n".join(lines + [end]) + "\n")


def image_markup(text, file, final_hero, sizes):
    if file.startswith("projects/"):
        return text

    def replace(match):
        tag, a = attributes(match[0])
        src = a.get("src", "")
        resolved = local(src, route(file))
        if not src or not resolved:
            return match[0]
        path = resolved[0]
        source_hero = PAGES[file].get("heroImage")
        is_hero = final_hero and path in (source_hero, final_hero) and not a.get("loading") == "lazy"
        changed = False
        if is_hero and tag == "img":
            a["src"] = final_hero
            a["loading"] = "eager"
            a["fetchpriority"] = "high"
            path = final_hero
            changed = True
        if path in sizes and (is_hero or not a.get("width") or not a.get("height")):
            a["width"], a["height"] = map(str, sizes[path])
            changed = True
        if not changed and not re.search(r"\s/\s+\w+=", match[0]):
            return match[0]
        a.pop("/", None)
        attrs = " ".join(k if v is None else f'{k}="{escape(v, quote=True)}"' for k, v in a.items())
        return f"<img {attrs} />"

    parts = SCRIPT.split(text)
    pattern = re.compile(r"<img\b(?:[^>\"']|\"[^\"]*\"|'[^']*')*>", re.I)
    return "".join(pattern.sub(replace, part) if i % 2 == 0 else part for i, part in enumerate(parts))


def build(images):
    from PIL import Image
    from seo_images import app_icons, optimize_hero, share_image

    files = file_inventory()
    if public_pages(files) != set(PAGES):
        raise SystemExit(f"Register every HTML page in scripts/seo.config.json: {sorted(public_pages(files) ^ set(PAGES))}")
    rows = []
    sizes, optimized = {}, {}
    if images:
        app_icons(ROOT, CONFIG)
    manifest = ROOT / "manifest.webmanifest"
    options = json.loads(manifest.read_text())
    options.update(name=BRAND, short_name="小巴老師", theme_color=CONFIG["themeColor"], start_url="/", scope="/")
    options["icons"] = [{"src": f"/icon-{size}.png", "sizes": f"{size}x{size}", "type": "image/png"} for size in (192, 512)]
    write(manifest, json.dumps(options, ensure_ascii=False, indent=2) + "\n")
    for source in sorted({v.get("heroImage") for v in PAGES.values() if v.get("heroImage")}):
        name = next(Path(p["ogImage"]).stem for p in PAGES.values() if p.get("heroImage") == source)
        if images:
            path, width, height = optimize_hero(ROOT, source, name)
        else:
            candidate = f"/assets/images/optimized/{name}-hero.webp"
            path = candidate if (ROOT / candidate.lstrip("/")).exists() else source
            with Image.open(ROOT / path.lstrip("/")) as image:
                width, height = image.size
        optimized[source] = path
        sizes[path] = (width, height)
        with Image.open(ROOT / source.lstrip("/")) as original:
            sizes[source] = original.size
    for file, settings in sorted(PAGES.items()):
        path = ROOT / file
        original = path.read_text()
        page = dict(settings)
        image_path = ROOT / page["ogImage"].lstrip("/")
        if images:
            dimensions = share_image(ROOT, CONFIG, page)
        else:
            with Image.open(image_path) as art:
                dimensions = (*art.size, Image.MIME[art.format])
        original_hero = page.get("heroImage", "")
        page["heroImage"] = optimized.get(original_hero, original_hero)
        text = canonical_links(normalize_headings(original, file), file, files)
        if file.startswith("pages/work/") and not page["noindex"]:
            previous_url = quote(SITE + "/" + file, safe="")
            canonical_url = quote(SITE + page["canonical"], safe="")
            text = text.replace(previous_url, canonical_url)
        text = image_markup(text, file, page["heroImage"], sizes)
        schemas = structured_data(file, page, text)
        text = HEAD.sub(lambda match: seo_head(match[1], page, dimensions, schemas), text, count=1)
        write(path, text)
        rows.append({
            "file": file, "route": route(file), "title": page["title"], "description": page["description"],
            "canonical": SITE + page["canonical"], "heroImage": SITE + page["heroImage"] if page["heroImage"] else "",
            "ogImage": SITE + page["ogImage"], "ogSource": page.get("ogSource") or original_hero,
            "ogAlt": page["ogAlt"], "ogWidth": dimensions[0], "ogHeight": dimensions[1],
            "ogBytes": image_path.stat().st_size, "schemaType": ",".join(item["@type"] for item in schemas),
            "noindex": "yes" if page["noindex"] else "no", "todo": page.get("todo", ""),
        })
    for file in sorted(f for f in files if f.startswith("components/") and f.endswith(".html")):
        path = ROOT / file
        write(path, canonical_links(path.read_text(), file, files))
    inventory(rows)
    redirects()
    print(f"Built {len(rows)} HTML heads and {sum(r['noindex']=='no' for r in rows)} sitemap routes.")


def audit():
    from PIL import Image

    rows = json.loads(MAP.read_text())
    files = file_inventory()
    errors = []
    links_checked = 0
    catalog_checked = 0
    expected_index = set()
    images = {}
    ids = {
        row["file"]: {a["id"] for _, a in Markup((ROOT / row["file"]).read_text()).tags if "id" in a}
        for row in rows
    }
    declared = {row["file"] for row in rows}
    if declared != public_pages(files):
        errors.append("HTML files and SEO inventory differ.")
    for row in rows:
        filename = row["file"]
        text = (ROOT / filename).read_text()
        head = HEAD.search(text)
        if not head:
            errors.append(f"{filename}: missing head")
            continue
        metadata = Markup(head[1])
        def values(key, name="name"):
            return [a.get("content") for tag, a in metadata.tags if tag == "meta" and a.get(name) == key]
        fields = [
            (values("description"), row["description"]), (values("og:title", "property"), row["title"]),
            (values("og:description", "property"), row["description"]), (values("og:url", "property"), row["canonical"]),
            (values("og:image", "property"), row["ogImage"]), (values("twitter:card"), "summary_large_image"),
            (values("twitter:image"), row["ogImage"]), (values("twitter:title"), row["title"]),
            (values("twitter:description"), row["description"]),
            ([a["href"] for tag, a in metadata.tags if tag == "link" and a.get("rel") == "canonical"], row["canonical"]),
        ]
        if any(actual != [expected] for actual, expected in fields):
            errors.append(f"{filename}: missing, duplicate or inconsistent metadata")
        if len(re.findall(r"<h1\b", text, re.I)) != 1 or not re.search(r'<html\b[^>]*\blang="zh-Hant"', text):
            errors.append(f"{filename}: expected one H1 and zh-Hant")
        schemas = [json.loads(s) for s in SCHEMA.findall(head[1])]
        if row["schemaType"] != ",".join(entry["@type"] for entry in schemas):
            errors.append(f"{filename}: missing or inconsistent JSON-LD")
        if row["noindex"] == "no":
            expected_index.add(row["canonical"])
            if not values("robots") or "noindex" in values("robots")[0]:
                errors.append(f"{filename}: unexpected robots directive")
        elif not values("robots") or "noindex" not in values("robots")[0]:
            errors.append(f"{filename}: missing noindex")
        og = ROOT / urlsplit(row["ogImage"]).path.lstrip("/")
        if urlsplit(row["ogImage"]).netloc != urlsplit(SITE).netloc or not og.is_file():
            errors.append(f"{filename}: non-public or missing social image")
        else:
            with Image.open(og) as image:
                if image.size != (row["ogWidth"], row["ogHeight"]):
                    errors.append(f"{filename}: invalid sharing image dimensions")
            images[filename] = hashlib.sha256(og.read_bytes()).hexdigest()
        for tag, a in Markup(text).tags:
            for key in {"a":("href",),"img":("src",),"source":("src",),"video":("src","poster"),
                        "iframe":("src",),"script":("src",),"link":("href",)}.get(tag, ()):
                value = a.get(key)
                if not value or value.startswith(("#", "data:", "mailto:", "tel:", "javascript:")):
                    continue
                target = local(value, row["route"])
                if target:
                    links_checked += 1
                    target_file = url_for_file(target[0], files)
                    if not target_file:
                        errors.append(f"{filename} {key}: {value}")
                    elif target[2] and target_file in ids and target[2] not in ids[target_file]:
                        errors.append(f"{filename}: missing anchor {value}")
    works_catalog = json.loads((ROOT / "assets/data/works.json").read_text())
    for work in works_catalog:
        for link in ["/pages/work/" + work["slug"], work["cover"], *work.get("gallery", [])]:
            target = local(link)
            if target:
                catalog_checked += 1
                if not url_for_file(target[0], files):
                    errors.append(f"works catalog ({work['slug']}): {link}")
    for photo in json.loads((ROOT / "assets/data/works-images.json").read_text()):
        name = photo if isinstance(photo, str) else photo.get("filename")
        if name:
            catalog_checked += 1
            if not any(p in files for p in ("assets/images/works/" + name, "assets/images/works/thumbs/" + name)):
                errors.append(f"graduation portfolio image: {name}")
    for post in json.loads((ROOT / "assets/data/blog-latest.json").read_text())["posts"]:
        catalog_checked += 1
        if "blog/" + post["slug"] + ".html" not in files:
            errors.append(f"blog catalog: {post['slug']}")
    for key in ("title", "description", "ogImage"):
        duplicates = [v for v, n in Counter(r[key] for r in rows).items() if n > 1]
        if duplicates:
            errors.append(f"Duplicates in {key}: {duplicates}")
    if len(set(images.values())) != len(images):
        errors.append("Duplicate social image file contents.")
    index = [loc.text for loc in ET.parse(SITEMAP).getroot().iter(f"{{{NS}}}loc")]
    if len(expected_index) != sum(r["noindex"] == "no" for r in rows) or set(index) != expected_index or len(index) != len(expected_index):
        errors.append("Sitemap must match the unique list of indexable canonicals.")
    report = {"pages": len(rows), "indexable": len(expected_index), "noindex": len(rows) - len(expected_index),
              "uniqueSocialImages": len(set(images.values())), "localLinksAndResources": links_checked, "catalogLinksAndResources": catalog_checked,
              "failures": errors}
    write(ROOT / "assets/data/seo-audit.json", json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("build", "check"))
    parser.add_argument("--skip-images", action="store_true", help="Use the existing OG and hero assets.")
    args = parser.parse_args()
    if args.command == "build":
        build(not args.skip_images)
    else:
        audit()

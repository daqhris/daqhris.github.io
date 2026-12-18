#!/usr/bin/env python3
"""Check the built pages that use the wall template: structure, pictures, links. Usage: check_site.py _site"""
import json
import os
import re
import sys
from html.parser import HTMLParser
from xml.etree import ElementTree

VOID = {"meta", "link", "br", "hr", "img", "input", "source", "track", "path", "wbr"}


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.errors, self.open, self.ids, self.links = [], [], [], []
        self.h1 = 0
        self.lang = self.wall = self.in_ld = False
        self.ld = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag not in VOID:
            self.open.append(tag)
        if tag == "html":
            self.lang, self.wall = bool(a.get("lang")), a.get("data-template") == "wall"
        if tag == "h1":
            self.h1 += 1
        if a.get("id"):
            self.ids.append(a["id"])
        if tag == "img":
            if a.get("alt") is None or (a["alt"] == "" and a.get("aria-hidden") != "true"):
                self.errors.append(f"picture without description: {a.get('src')}")
            if not a.get("width") or not a.get("height"):
                self.errors.append(f"picture without size: {a.get('src')}")
            self.links.append(a.get("src") or "")
            self.links += [s.strip().split(" ")[0] for s in (a.get("srcset") or "").split(",") if s.strip()]
        if tag in ("a", "link") and "href" in a:
            self.links.append(a["href"] or "")
        if tag in ("script", "source", "audio") and a.get("src"):
            self.links.append(a["src"])
        if tag == "script" and a.get("type") == "application/ld+json":
            self.in_ld = True

    def handle_data(self, data):
        if self.in_ld:
            self.ld += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_ld = False
        if tag in VOID:
            return
        if self.open and self.open[-1] == tag:
            self.open.pop()
        else:
            self.errors.append(f"tag </{tag}> does not match line {self.getpos()[0]}")


def exists(site, url):
    path = url.split("#")[0].split("?")[0]
    full = os.path.join(site, path.lstrip("/"))
    return any(os.path.isfile(p) for p in (full, full + ".html", os.path.join(full, "index.html")))


def check(site):
    errors, pages = [], 0
    for folder, _, files in os.walk(site):
        for name in sorted(files):
            if not name.endswith(".html"):
                continue
            path = os.path.join(folder, name)
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if 'data-template="wall"' not in text:
                continue
            pages += 1
            p = Page()
            p.feed(text)
            found = list(p.errors)
            if p.open:
                found.append("unclosed tags: " + ", ".join(p.open))
            if p.h1 != 1:
                found.append(f"{p.h1} main headings, expected 1")
            if not p.lang:
                found.append("no language")
            found += [f"id used twice: {i}" for i in sorted({i for i in p.ids if p.ids.count(i) > 1})]
            for url in p.links:
                if url == "":
                    found.append("empty link")
                elif url.startswith("#"):
                    if url[1:] not in p.ids:
                        found.append(f"no target for {url}")
                elif url.startswith("/") and not exists(site, url):
                    found.append(f"broken link: {url}")
            if 'rel="alternate" hreflang' in text and not re.search(r'<time datetime="\d{4}-\d\d-\d\d">', text):
                found.append("no update date in the footer")
            if "{{" in text or "{%" in text:
                found.append("unrendered template code")
            if p.ld:
                try:
                    json.loads(p.ld)
                except ValueError as e:
                    found.append(f"structured data is not valid: {e}")
            errors += [f"{os.path.relpath(path, site)}: {e}" for e in found]
            print(f"{os.path.relpath(path, site)}: {text.count('<img ')} pictures, {len(p.links)} links")
    return pages, errors


def check_sitemap(site):
    """Every address in the sitemap must exist, except those built from other repositories."""
    home, others = "https://daqhris.com", ("/god-bless-usa/",)
    try:
        tree = ElementTree.parse(os.path.join(site, "sitemap.xml"))
    except (OSError, ElementTree.ParseError) as e:
        return [f"sitemap.xml: {e}"]
    urls = [e.text for e in tree.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
    errors = [f"sitemap.xml: listed twice: {u}" for u in sorted({u for u in urls if urls.count(u) > 1})]
    for url in urls + [e.get("href") for e in tree.iter("{http://www.w3.org/1999/xhtml}link")]:
        path = url[len(home):]
        if not url.startswith(home + "/"):
            errors.append(f"sitemap.xml: other website: {url}")
        elif not path.startswith(others) and not exists(site, path):
            errors.append(f"sitemap.xml: no such page: {url}")
    print(f"sitemap.xml: {len(urls)} addresses")
    return errors


if __name__ == "__main__":
    count, problems = check(sys.argv[1] if len(sys.argv) > 1 else "_site")
    problems += check_sitemap(sys.argv[1] if len(sys.argv) > 1 else "_site")
    for problem in problems:
        print("ERROR", problem)
    print(f"{count} pages checked, {len(problems)} problem(s)")
    sys.exit(1 if problems or not count else 0)

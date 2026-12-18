#!/usr/bin/env python3
"""Find when the content of each page last changed, from the git history. Needs the full history and PyYAML.

Writes _data/updated.json (address -> date, commit), read by the footer, the sitemap and the structured data,
and adds the date to the footer of the pages that do not use the template. Run it before Jekyll, on a copy:
the results are not meant to be committed. With --print, only shows the dates.

It compares words, not files: template, style and layout changes do not count, and a correction in French does
not change the date of the Dutch page. To set a date by hand, put `updated: 2025-01-03` in the front matter of
a page. It holds until the content changes again; after that, git decides.
"""
import fnmatch
import html
import json
import os
import re
import subprocess
import sys

import yaml

REPO = "https://github.com/daqhris/daqhris.github.io"
# What each page shows: files of _data, or only some of their entries. Keep in step with _includes.
SOURCES = {
    "home": {"landing": ["*"], "works": ["*"], "record": ["*"]},
    "works": {"works": ["*"]},
    "about": {"about": ["*"], "cv": ["*"], "record": ["*"]},
    "venice": {"venice": ["*"], "landing": ["legal*", "technological*", "cosmic*", "minds*"]},
    "contact": {"contact": ["*"]},
}
# Pages with their text in the file itself: address -> file
SINGLE = {"/legal": "legal.html", "/MASP_Script_Simulation": "MASP_Script_Simulation.html"}
# Those outside the template, where the date is added to the footer here
STAMPED = {"/MASP_Script_Simulation": '<p>Contenu mis à jour · Content updated · <span lang="ar" dir="rtl">آخر تحديث للمحتوى</span> : '}


def git(*args):
    env = dict(os.environ, TZ="Europe/Brussels")
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", env=env)


def history(files):
    """Commits of the main line that touched these files, newest first: (commit, date)."""
    out = git("log", "--first-parent", "--date=format-local:%Y-%m-%d", "--format=%H %cd", "--", *files).stdout
    return [line.split(" ") for line in out.splitlines()]


_cache = {}


def read(commit, path):
    if (commit, path) not in _cache:
        shown = git("show", f"{commit}:{path}")
        _cache[commit, path] = shown.stdout if shown.returncode == 0 else ""
    return _cache[commit, path]


def in_language(value, lang):
    """The same data with one language kept, without picture sizes."""
    if isinstance(value, dict):
        if "en" in value:
            return in_language(value.get(lang), lang)
        return {k: in_language(v, lang) for k, v in value.items() if k not in ("width", "height")}
    if isinstance(value, list):
        return [in_language(v, lang) for v in value]
    return value


_parsed = {}


def data_content(commit, sources, lang):
    content = {}
    for name, wanted in sources.items():
        text = read(commit, f"_data/{name}.yml")
        if text not in _parsed:
            try:
                _parsed[text] = yaml.safe_load(text)
            except yaml.YAMLError:
                _parsed[text] = None
        data = _parsed[text]
        if isinstance(data, dict):
            data = {k: v for k, v in data.items() if any(fnmatch.fnmatch(k, w) for w in wanted)}
        content[name] = in_language(data, lang)
    return json.dumps(content, sort_keys=True, default=str)


def front_matter(text):
    found = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (found.group(1), text[found.end():]) if found else ("", text)


def file_content(commit, path):
    """The visible words of a page, and its translations when they are kept in a script."""
    body = front_matter(read(commit, path))[1]
    translations = re.findall(r"^const I18N = .*$", body, re.M)
    body = re.sub(r"<!--.*?-->|<(script|style|head)\b.*?</\1>", " ", body, flags=re.S)
    words = html.unescape(re.sub(r"<[^>]+>", " ", body)).split()
    return " ".join(words + translations)


def set_by_hand(commit, path):
    found = re.search(r"^updated: *(\d{4}-\d\d-\d\d) *$", front_matter(read(commit, path))[0], re.M)
    return found.group(1) if found else None


def last_change(page, files, content):
    """The commit that last changed the content, unless a date set by hand is as recent as that change."""
    commits = history(files + [page])
    if not commits:
        sys.exit(f"No history for {page}: is this a full clone?")
    manual = set_by_hand("HEAD", page)
    for (commit, day), older in zip(commits, commits[1:] + [None]):
        if older and content(commit) == content(older[0]):
            continue
        if manual and (not older or set_by_hand(older[0], page) != manual):
            return {"date": manual, "url": f"{REPO}/commits/master/{page}"}
        return {"date": day, "url": f"{REPO}/commit/{commit}"}


def page_file(address):
    path = address.strip("/")
    return next(p for p in (f"{path}.html", "index.html") if os.path.isfile(p))


def main():
    if git("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
        sys.exit("The full git history is needed (fetch-depth: 0).")
    with open("_data/i18n.yml", encoding="utf-8") as f:
        pages = yaml.safe_load(f)["pages"]
    dates = {}
    for key, addresses in pages.items():
        files = [f"_data/{name}.yml" for name in SOURCES[key]]
        for lang, address in addresses.items():
            dates[address] = last_change(page_file(address), files, lambda c: data_content(c, SOURCES[key], lang))
    for address, path in SINGLE.items():
        dates[address] = last_change(path, [], lambda c: file_content(c, path))
    for address, d in dates.items():
        print(d["date"], address, d["url"].rsplit("/", 1)[1][:12])
    if "--print" in sys.argv:
        return
    with open("_data/updated.json", "w", encoding="utf-8") as f:
        json.dump(dates, f, indent=1)
    for address, label in STAMPED.items():
        d, path = dates[address], SINGLE[address]
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        if text.count("</footer>") != 1:
            sys.exit(f"{path}: expected one footer")
        line = f'{label}<a href="{d["url"]}"><time datetime="{d["date"]}">{d["date"]}</time></a></p>\n</footer>'
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text.replace("</footer>", line))


if __name__ == "__main__":
    main()

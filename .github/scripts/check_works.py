#!/usr/bin/env python3
"""Check _data: required fields of the works, unique ids, image permissions, and four languages everywhere."""
import os
import re
import sys

import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
LANGS = ("en", "fr", "nl", "zh")
VOICES = {"image", "stage", "sound", "text", "code"}
STATUSES = {"finished", "ongoing", "draft"}
PERMISSIONS = {"own", "granted", "to-confirm"}
REQUIRED = ("id", "title", "voice", "period", "sort", "featured", "status",
            "role", "place", "summary", "image", "links", "credits")


def check(works, root=ROOT):
    errors, seen = [], set()
    for n, work in enumerate(works, 1):
        name = work.get("id") or f"entry {n}"

        def fail(text, name=name):
            errors.append(f"{name}: {text}")

        missing = [k for k in REQUIRED if k not in work]
        if missing:
            fail("missing " + ", ".join(missing))
            continue
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(work["id"])):
            fail("id must use lower-case letters, digits and hyphens")
        if work["id"] in seen:
            fail("id is used twice")
        seen.add(work["id"])
        if work["voice"] not in VOICES:
            fail(f"unknown voice {work['voice']!r}")
        if work["status"] not in STATUSES:
            fail(f"unknown status {work['status']!r}")
        if not isinstance(work["sort"], int):
            fail("sort must be a year")
        if not isinstance(work["featured"], bool):
            fail("featured must be true or false")

        translated = [("role", work["role"]), ("summary", work["summary"])]
        translated += [("place", work["place"])] if isinstance(work["place"], dict) else []
        translated += [("credit", c) for c in work["credits"] if isinstance(c, dict)]
        translated += [("machine role", m["role"]) for m in work.get("machines") or [] if isinstance(m.get("role"), dict)]
        if not work["links"]:
            fail("needs at least one link")
        for link in work["links"]:
            translated.append((f"label of {link.get('url')}", link.get("label") or {}))
            if not str(link.get("url", "")).startswith("https://"):
                fail(f"link must start with https://: {link.get('url')}")
        for field, texts in translated:
            lacking = [lang for lang in LANGS if not str(texts.get(lang) or "").strip()]
            if lacking:
                fail(f"{field} lacks {', '.join(lacking)}")

        for image in [work["image"]] + (work.get("gallery") or []):
            if image.get("permission") not in PERMISSIONS:
                fail(f"unknown image permission {image.get('permission')!r}")
            if not image.get("file"):
                continue
            if image.get("permission") == "to-confirm":
                fail("picture added before its permission is confirmed")
            alt = image.get("alt") or {}
            if not isinstance(alt, dict) or any(not alt.get(lang) for lang in LANGS):
                fail("picture needs alt text in " + ", ".join(LANGS))
            if not image.get("credit") or not image.get("width") or not image.get("height"):
                fail("picture needs a credit, width and height")
            small = image["file"].replace(".webp", "-600.webp")
            if not os.path.isfile(os.path.join(root, small.lstrip("/"))):
                fail(f"smaller copy not found: {small}")
            if not os.path.isfile(os.path.join(root, image["file"].lstrip("/"))):
                fail(f"picture not found: {image['file']}")
        for machine in work.get("machines") or []:
            lacking = [k for k in ("name", "maker", "role", "evidence") if not machine.get(k)]
            if lacking:
                fail(f"machine entry lacks {', '.join(lacking)}")
    for work in works:
        for part in work.get("parts") or []:
            if part not in seen:
                errors.append(f"{work.get('id')}: unknown part {part!r}")
    return errors


def check_texts(node, where):
    """Every group of texts with an English version needs the other three languages too."""
    errors = []
    if isinstance(node, dict):
        if "en" in node:
            lacking = [lang for lang in LANGS if not str(node.get(lang) or "").strip()]
            if lacking:
                errors.append(f"{where}: lacks {', '.join(lacking)} for {str(node['en'])[:50]!r}")
        else:
            for k, v in node.items():
                errors += check_texts(v, f"{where}.{k}")
    elif isinstance(node, list):
        for v in node:
            errors += check_texts(v, where)
    return errors


if __name__ == "__main__":
    with open(os.path.join(ROOT, "_data", "works.yml"), encoding="utf-8") as f:
        data = yaml.safe_load(f)
    problems = check(data)
    for name in ("about", "contact", "cv", "i18n", "landing", "record", "venice"):
        with open(os.path.join(ROOT, "_data", name + ".yml"), encoding="utf-8") as f:
            problems += check_texts(yaml.safe_load(f), name)
    for p in problems:
        print("ERROR", p)
    print(f"{len(data)} works checked, {len(problems)} problem(s)")
    sys.exit(1 if problems else 0)

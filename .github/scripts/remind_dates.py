#!/usr/bin/env python3
"""Warn when the content of a page changed but its date in _data/updated.yml did not. Usage: remind_dates.py origin/master"""
import re
import subprocess
import sys

PAGES = {"home": ["_data/landing.yml", "_data/works.yml", "_data/record.yml"],
         "about": ["_data/about.yml", "_data/cv.yml", "_data/record.yml"],
         "works": ["_data/works.yml"], "venice": ["_data/venice.yml"], "contact": ["_data/contact.yml"],
         "legal": ["legal.html"], "masp": ["MASP_Script_Simulation.html"]}


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8").stdout


def dates(commit):
    return dict(re.findall(r"^(\w+): (\d{4}-\d\d-\d\d)", git("show", f"{commit}:_data/updated.yml"), re.M))


base = git("merge-base", sys.argv[1], "HEAD").strip()
changed, before, now = git("diff", "--name-only", base, "HEAD").split(), dates(base), dates("HEAD")
for page, files in PAGES.items():
    touched = [f for f in files if f in changed]
    # A second change on the same day needs no new date
    today = git("log", "-1", "--format=%cs", "--", *files).strip()
    if touched and now.get(page) in (before.get(page), None) and now.get(page) != today:
        print(f"::warning file=_data/updated.yml::{', '.join(touched)} changed, but the date of {page} is still {now.get(page)}")
if f'<time datetime="{now.get("masp")}">' not in git("show", "HEAD:MASP_Script_Simulation.html"):
    print("::warning file=MASP_Script_Simulation.html::The date in its footer differs from _data/updated.yml")

#!/usr/bin/env python3
"""Erkennt veraltete Versions- und Zahlenangaben in README.md.

Die Angaben im README tragen unsichtbare Marken:

    <!-- release: decolab -->v0.3.1
    <!-- count: dns-domains -->2,200+

release:  Die Version muss dem neuesten Release des Repos entsprechen.
count:    Die Mindestzahl ("2,200+") muss von der aktuell erzeugten
          Blockliste (lists/manifest.json in dns-blocklist-builder) noch
          erreicht werden. Liegt der echte Wert mehr als 25 % darueber,
          gibt es nur einen Hinweis.
fact:     Die Zahl muss genau der Angabe im jeweiligen Projekt entsprechen
          (<!-- fact: dwc-brands -->13).
measured: Tag einer Messung, die niemand von aussen pruefen kann. Nach
          60 Tagen gibt es einen Hinweis, nach 120 Tagen einen Fehler.
Ausserdem: Ein verlinktes Projekt mit Release, aber ohne Marke, ergibt
einen Hinweis (Version fehlt im Profil). Ein oeffentliches eigenes Repo,
das im README gar nicht verlinkt ist, ist ein Fehler (Forks und
archivierte Repos ausgenommen).

Nutzt GH_TOKEN oder GITHUB_TOKEN, wenn gesetzt (hoeheres API-Limit).
Nur Standardbibliothek.

    python3 tools/check_claims.py
    python3 tools/check_claims.py --fix    # Versionsnummern vorher eintragen
"""

import datetime
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OWNER = "DanielEnki420"
COUNT_SOURCES = {
    "dns-domains": (f"https://raw.githubusercontent.com/{OWNER}/"
                    "dns-blocklist-builder/main/lists/manifest.json",
                    lambda d: d["domains"]),
}
RELEASE = re.compile(r"<!--\s*release:\s*([\w.-]+)\s*-->\s*(v?\d+(?:\.\d+)+)")
COUNT = re.compile(r"<!--\s*count:\s*([\w.-]+)\s*-->\s*([\d,]+)\+")
RAW = f"https://raw.githubusercontent.com/{OWNER}/"


def pick_match(pattern, group=1):
    """Liest eine Zahl aus einem fremden README; fehlt sie, ist das ein Fehler."""
    def pick(text):
        m = re.search(pattern, text)
        if not m:
            raise ValueError(f"Muster nicht gefunden: {pattern}")
        return int(m.group(group))
    return pick


SOIL_PLANS = r"\*\*(\d+) Hersteller in (\d+) Plänen\*\*"
FACT_SOURCES = {
    "dwc-brands": (RAW + "dwc-grower-edition/main/README.md",
                   pick_match(r"\*\*(\d+) Dünger-Marken")),
    "soil-makers": (RAW + "soil-coco-grower-edition/main/README.md",
                    pick_match(SOIL_PLANS, 1)),
    "soil-plans": (RAW + "soil-coco-grower-edition/main/README.md",
                   pick_match(SOIL_PLANS, 2)),
    "dns-categories": (RAW + "dns-blocklist-builder/main/lists/manifest.json",
                       lambda text: len(json.loads(text)["categories"])),
}
FACT = re.compile(r"<!--\s*fact:\s*([\w.-]+)\s*-->\s*(\d+)")
MEASURED = re.compile(r"<!--\s*measured:\s*(\S+)\s*-->")
MEASURED_NOTE_DAYS, MEASURED_FAIL_DAYS = 60, 120
REPO_LINK = re.compile(rf"https://github\.com/{OWNER}/([\w.-]+)")


def get_json(url, api=False):
    headers = {"User-Agent": "profile-readme-claims-check"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if api:
        headers["Accept"] = "application/vnd.github+json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def get_text(url):
    req = urllib.request.Request(
        url, headers={"User-Agent": "profile-readme-claims-check"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def public_repos():
    """Eigene oeffentliche Repos ohne Forks, Archive und das Profil-Repo."""
    names, page = set(), 1
    while True:
        batch = get_json(f"https://api.github.com/users/{OWNER}/repos"
                         f"?type=owner&per_page=100&page={page}", api=True)
        names |= {r["name"] for r in batch
                  if not (r["fork"] or r["archived"] or r["private"])}
        if len(batch) < 100:
            return names - {OWNER}
        page += 1


def check_facts(text, errors):
    for name, claimed in FACT.findall(text):
        if name not in FACT_SOURCES:
            errors.append(f"{name}: keine Datenquelle hinterlegt")
            continue
        url, pick = FACT_SOURCES[name]
        try:
            actual = pick(get_text(url))
        except (OSError, ValueError, KeyError, TypeError) as e:
            errors.append(f"{name}: Datenquelle nicht lesbar oder "
                          f"ungueltig ({url}): {e}")
            continue
        if actual != int(claimed):
            errors.append(f"{name}: README sagt {claimed}, "
                          f"tatsaechlich {actual} ({url})")
        else:
            print(f"ok    {name}: {claimed}")


def check_measured(text, errors, notes, today):
    for day in MEASURED.findall(text):
        try:
            age = (today - datetime.date.fromisoformat(day)).days
        except ValueError:
            errors.append(f"Messdatum nicht lesbar: {day}")
            continue
        if age < 0:
            errors.append(f"Messdatum liegt in der Zukunft: {day}")
        elif age > MEASURED_FAIL_DAYS:
            errors.append(f"Messung vom {day} ist {age} Tage alt - neu messen")
        elif age > MEASURED_NOTE_DAYS:
            notes.append(f"Messung vom {day} ist {age} Tage alt")
        else:
            print(f"ok    Messung vom {day} ({age} Tage alt)")


def check_missing(text, errors):
    try:
        repos = public_repos()
    except (OSError, ValueError, KeyError, TypeError) as e:
        errors.append(f"Liste der oeffentlichen Repos nicht lesbar: {e}")
        return
    if not repos:
        errors.append("Liste der oeffentlichen Repos ist leer")
        return
    missing = sorted(repos - set(REPO_LINK.findall(text)))
    for repo in missing:
        errors.append(f"{repo}: oeffentliches Repo fehlt im README")
    if not missing:
        print(f"ok    alle {len(repos)} oeffentlichen Repos sind verlinkt")


def fix_versions():
    """Traegt die neuesten Versionsnummern ein; alles andere bleibt."""
    path = ROOT / "README.md"
    text = path.read_text(encoding="utf-8")

    def newest(m):
        tag = latest_release(m.group(1))
        if tag is None or tag == m.group(2):
            return m.group(0)
        print(f"neu   {m.group(1)}: {m.group(2)} -> {tag}")
        return m.group(0)[:-len(m.group(2))] + tag

    new = RELEASE.sub(newest, text)
    if new != text:
        path.write_text(new, encoding="utf-8")


def latest_release(repo):
    try:
        data = get_json(f"https://api.github.com/repos/{OWNER}/{repo}"
                        "/releases/latest", api=True)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return data["tag_name"]


def main(today=None):
    today = today or datetime.datetime.now(datetime.timezone.utc).date()
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    errors, notes = [], []

    marked = {}
    for repo, version in RELEASE.findall(text):
        marked[repo] = version
        tag = latest_release(repo)
        if tag is None:
            errors.append(f"{repo}: README nennt {version}, "
                          "aber das Repo hat kein Release")
        elif tag != version:
            errors.append(f"{repo}: README nennt {version}, "
                          f"neuestes Release ist {tag}")
        else:
            print(f"ok    {repo} {version}")

    for name, claimed in COUNT.findall(text):
        if name not in COUNT_SOURCES:
            errors.append(f"{name}: keine Datenquelle hinterlegt")
            continue
        url, pick = COUNT_SOURCES[name]
        try:
            actual = int(pick(get_json(url)))
        except (OSError, ValueError, KeyError, TypeError) as e:
            errors.append(f"{name}: Datenquelle nicht lesbar oder "
                          f"ungueltig ({url}): {e}")
            continue
        floor = int(claimed.replace(",", ""))
        if actual < floor:
            errors.append(f"{name}: README sagt {claimed}+, "
                          f"tatsaechlich {actual} ({url})")
        else:
            print(f"ok    {name}: {claimed}+ (tatsaechlich {actual})")
            if actual > floor * 1.25:
                notes.append(f"{name}: tatsaechlich {actual}, README sagt "
                             f"nur {claimed}+ - Angabe anheben?")

    check_facts(text, errors)
    check_measured(text, errors, notes, today)
    check_missing(text, errors)

    linked = sorted(set(REPO_LINK.findall(text)) - {OWNER} - set(marked))
    for repo in linked:
        tag = latest_release(repo)
        if tag:
            notes.append(f"{repo}: hat Release {tag}, README nennt "
                         "keine Version")

    for n in notes:
        print(f"HINWEIS {n}")
    for e in errors:
        print(f"FEHLER  {e}")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("## Versions- und Zahlenangaben\n\n")
            for line in ([f"- FEHLER: {e}" for e in errors]
                         + [f"- Hinweis: {n}" for n in notes]
                         or ["- alles aktuell"]):
                f.write(line + "\n")
    return 1 if errors else 0


if __name__ == "__main__":
    if "--fix" in sys.argv[1:]:
        fix_versions()
    sys.exit(main())

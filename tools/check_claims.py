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
Ausserdem: Ein verlinktes Projekt mit Release, aber ohne Marke, ergibt
einen Hinweis (Version fehlt im Profil).

Nutzt GH_TOKEN oder GITHUB_TOKEN, wenn gesetzt (hoeheres API-Limit).
Nur Standardbibliothek.

    python3 tools/check_claims.py
"""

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


def latest_release(repo):
    try:
        data = get_json(f"https://api.github.com/repos/{OWNER}/{repo}"
                        "/releases/latest", api=True)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    return data["tag_name"]


def main():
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
    sys.exit(main())

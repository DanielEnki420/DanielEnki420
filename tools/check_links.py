#!/usr/bin/env python3
"""Prueft alle Links in README.md, nur Standardbibliothek.

Intern:  Anker (#...) muessen zu einer Ueberschrift passen; Links und Bilder
         in dieses Repo (raw.githubusercontent.com/.../DanielEnki420/...,
         github.com/.../blob/...) werden gegen die lokale Datei geprueft, damit
         ein PR mit neuen Grafiken nicht an main scheitert.
Extern:  HEAD, bei Bedarf GET, bis zu drei Versuche. Als defekt gilt ein Link
         nur, wenn jeder Versuch 404/410 oder einen DNS-Fehler liefert.
         401/403/429/5xx und Zeitueberschreitungen sind "unbestaetigt": sie
         werden gemeldet, lassen die Pruefung aber nicht scheitern (manche
         Seiten sperren Bots).

    python3 tools/check_links.py

Exit-Code 0 = keine bestaetigt defekten Links, 1 = mindestens einer.
"""

import html
import os
import pathlib
import re
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OWN_REPO = "DanielEnki420/DanielEnki420"
UA = "profile-readme-link-check (+https://github.com/DanielEnki420/DanielEnki420)"
TIMEOUT = 20
ATTEMPTS = 3

URL_ATTR = re.compile(r'(?:href|src|srcset)="([^"]+)"')
MD_LINK = re.compile(r'\]\(([^)\s]+)\)')


def heading_slugs(text):
    """GitHub-Anker: klein, Satzzeichen weg, Leerzeichen zu Bindestrich."""
    slugs = set()
    for line in text.splitlines():
        m = re.match(r"#{1,6}\s+(.*)", line)
        if not m:
            continue
        title = re.sub(r"<[^>]+>", "", m.group(1)).strip().lower()
        slug = re.sub(r"[^\w\- ]", "", title, flags=re.UNICODE)
        slugs.add(slug.replace(" ", "-"))
    return slugs


def collect(text):
    urls = []
    for raw in URL_ATTR.findall(text) + MD_LINK.findall(text):
        url = html.unescape(raw).split()[0]   # srcset kann "url 2x" sein
        if url not in urls:
            urls.append(url)
    return urls


def local_target(url):
    """Pfad im Repo, wenn der Link auf eine Datei dieses Repos zeigt."""
    for prefix in (f"https://raw.githubusercontent.com/{OWN_REPO}/",
                   f"https://github.com/{OWN_REPO}/blob/",
                   f"https://github.com/{OWN_REPO}/raw/"):
        if url.startswith(prefix):
            rest = url[len(prefix):].split("#")[0].split("?")[0]
            return rest.split("/", 1)[1] if "/" in rest else ""
    return None


def fetch_status(url):
    """(Status, Fehlertext). Status None = keine HTTP-Antwort."""
    last = (None, "")
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method,
                                     headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                return r.status, ""
        except urllib.error.HTTPError as e:
            last = (e.code, e.reason)
            if e.code in (404, 410) and method == "GET":
                return last
            # Manche Server koennen kein HEAD: dann mit GET nachfragen.
            continue
        except urllib.error.URLError as e:
            reason = e.reason
            if isinstance(reason, socket.gaierror):
                return None, f"DNS: {reason}"
            last = (None, str(reason))
        except (TimeoutError, socket.timeout) as e:
            last = (None, f"Zeitueberschreitung: {e}")
    return last


def check_external(url):
    """'ok', 'broken' oder 'unconfirmed', dazu eine Notiz."""
    results = []
    for attempt in range(ATTEMPTS):
        status, note = fetch_status(url)
        if status is not None and status < 400:
            return "ok", str(status)
        results.append((status, note))
        definite = status in (404, 410) or note.startswith("DNS:")
        if not definite and attempt == ATTEMPTS - 1:
            break
        time.sleep(2 * (attempt + 1))
    if all(s in (404, 410) or n.startswith("DNS:") for s, n in results):
        return "broken", f"{results[-1][0]} {results[-1][1]}".strip()
    return "unconfirmed", f"{results[-1][0]} {results[-1][1]}".strip()


def main():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    slugs = heading_slugs(text)
    rows, broken, unconfirmed = [], 0, 0

    for url in collect(text):
        if url.startswith("#"):
            ok = url[1:] in slugs
            state, note = ("ok", "Anker") if ok else ("broken", "Anker fehlt")
        elif url.startswith("mailto:"):
            state, note = "ok", "mailto"
        elif not urllib.parse.urlparse(url).scheme:
            ok = (ROOT / url.split("#")[0]).exists()
            state, note = ("ok", "lokal") if ok else ("broken", "Datei fehlt")
        elif (path := local_target(url)) is not None:
            ok = (ROOT / path).exists()
            state, note = (("ok", f"lokal: {path}") if ok
                           else ("broken", f"Datei fehlt: {path}"))
        else:
            state, note = check_external(url)
        broken += state == "broken"
        unconfirmed += state == "unconfirmed"
        mark = {"ok": "ok", "broken": "DEFEKT", "unconfirmed": "unbestaetigt"}
        rows.append((mark[state], url, note))
        print(f"{mark[state]:13} {url}  ({note})")

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write("## Links in README.md\n\n| Ergebnis | Link | Notiz |\n"
                    "|---|---|---|\n")
            for mark, url, note in rows:
                f.write(f"| {mark} | {url} | {note} |\n")

    print(f"\n{len(rows)} Links, {broken} defekt, {unconfirmed} unbestaetigt")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())

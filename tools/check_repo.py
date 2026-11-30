#!/usr/bin/env python3
"""Offline-Pruefungen fuer das Profil-Repo, nur Standardbibliothek.

1. Jede .py-Datei laesst sich kompilieren (Syntax).
2. Jede SVG unter assets/ und archiv/assets/ ist wohlgeformtes XML mit
   <svg>-Wurzel im SVG-Namensraum und einer viewBox.
3. Jede Grafik, die README.md aus diesem Repo einbindet, liegt lokal vor,
   und jede SVG in assets/ wird auch eingebunden (keine Waisen).

    python3 tools/check_repo.py

Exit-Code 0 = alles in Ordnung, 1 = mindestens ein Fehler.
"""

import pathlib
import py_compile
import re
import sys
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
SVG_NS = "{http://www.w3.org/2000/svg}"
OWN_RAW = re.compile(
    r"https://raw\.githubusercontent\.com/DanielEnki420/DanielEnki420/"
    r"[^/]+/([^\"'\s)]+)")
OWN_BLOB = re.compile(
    r"https://github\.com/DanielEnki420/DanielEnki420/blob/[^/]+/"
    r"([^\"'\s)#]+)")

errors = []


def fail(msg):
    errors.append(msg)
    print(f"FEHLER: {msg}")


def check_python():
    files = sorted(p for p in ROOT.rglob("*.py") if ".git" not in p.parts)
    for f in files:
        try:
            py_compile.compile(str(f), doraise=True, cfile=None,
                               optimize=-1, invalidation_mode=None)
        except py_compile.PyCompileError as e:
            fail(f"Python-Syntax {f.relative_to(ROOT)}: {e.msg}")
    print(f"Python: {len(files)} Dateien geprueft")


def check_svgs():
    active = sorted((ROOT / "assets").glob("*.svg"))
    archived = sorted((ROOT / "archiv" / "assets").glob("*.svg"))
    for f in active + archived:
        rel = f.relative_to(ROOT)
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError as e:
            fail(f"SVG kein gueltiges XML: {rel}: {e}")
            continue
        if root.tag != f"{SVG_NS}svg":
            fail(f"SVG-Wurzel ist nicht <svg> im SVG-Namensraum: {rel}")
        if not root.get("viewBox"):
            fail(f"SVG ohne viewBox: {rel}")
    print(f"SVG: {len(active)} aktiv, {len(archived)} im Archiv geprueft")
    return active


def check_references(active):
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    refs = set(OWN_RAW.findall(readme)) | set(OWN_BLOB.findall(readme))
    for ref in sorted(refs):
        if not (ROOT / ref).is_file():
            fail(f"README verweist auf fehlende Datei: {ref}")
    used = {r for r in refs if r.startswith("assets/")}
    for f in active:
        rel = f.relative_to(ROOT).as_posix()
        if rel not in used:
            fail(f"SVG wird im README nicht eingebunden: {rel}")
    print(f"Verweise: {len(refs)} lokale Dateien aus README.md geprueft")


def main():
    check_python()
    active = check_svgs()
    check_references(active)
    if errors:
        print(f"\n{len(errors)} Fehler")
        return 1
    print("\nAlles in Ordnung")
    return 0


if __name__ == "__main__":
    sys.exit(main())

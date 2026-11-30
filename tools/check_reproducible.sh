#!/bin/sh
# Laesst alle Generatoren laufen und prueft, dass die eingecheckten Grafiken
# genau dem entsprechen, was die Skripte erzeugen (leerer Diff, keine neuen
# Dateien). Aufruf aus dem Repo-Wurzelverzeichnis:
#
#     sh tools/check_reproducible.sh
set -eu

cd "$(dirname "$0")/.."
for gen in generate_banner.py generate_icons.py generate_divider.py; do
  echo "== $gen"
  python3 -B "$gen"
done

if [ -n "$(git status --porcelain -- assets)" ]; then
  echo "FEHLER: Die Generatoren erzeugen andere Grafiken als eingecheckt:"
  git status --porcelain -- assets
  git --no-pager diff --stat -- assets
  exit 1
fi
echo "Reproduzierbar: assets/ unveraendert"

"""Correctness-Tests fuer tools/, nur Standardbibliothek, ohne Netzwerk.

    python3 -B -m unittest discover -s tests -v

Jeder Negativtest baut einen echten Fehler ein (falsche Version, zu kleine
Zahl, kaputte SVG, ...) und prueft, dass das Werkzeug ihn meldet.
"""

import contextlib
import datetime
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
import urllib.error
from unittest import mock

REPO = pathlib.Path(__file__).resolve().parent.parent
TOOLS = REPO / "tools"


def load(name):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_quiet(fn):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = fn()
    return code, out.getvalue()


class TempRepo(unittest.TestCase):
    """Legt ein leeres Repo-Verzeichnis an und biegt ROOT darauf um."""

    module = None

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.mod = load(self.module)
        self.mod.ROOT = self.tmp
        env = mock.patch.dict(os.environ, {}, clear=False)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p


# --------------------------------------------------------------- claims

README_CLAIMS = ("<!-- release: decolab -->v0.3.1\n"
                 "<!-- count: dns-domains -->2,200+ domains\n")


class ClaimsTest(TempRepo):
    module = "check_claims"

    def run_claims(self, readme=README_CLAIMS, tag="v0.3.1",
                   domains=2332, source_error=None):
        # Mit Projektlink: hier geht es um Zahlen, nicht um Vollstaendigkeit.
        self.write("README.md", readme
                   + "https://github.com/DanielEnki420/decolab\n")

        def get_json(url, api=False):
            if source_error:
                raise source_error
            return domains

        with mock.patch.object(self.mod, "latest_release",
                               return_value=tag), \
             mock.patch.object(self.mod, "get_json", side_effect=get_json):
            self.mod.COUNT_SOURCES = {
                "dns-domains": ("https://example.invalid/manifest.json",
                                lambda d: d["domains"]
                                if isinstance(d, dict) else d)}
            with mock.patch.object(self.mod, "public_repos",
                                   return_value={"decolab"}):
                return run_quiet(self.mod.main)

    def test_current_values_pass(self):
        code, out = self.run_claims()
        self.assertEqual(code, 0, out)
        self.assertIn("ok    decolab v0.3.1", out)
        self.assertIn("tatsaechlich 2332", out)

    def test_wrong_version_fails(self):
        code, out = self.run_claims(tag="v0.4.0")
        self.assertEqual(code, 1)
        self.assertIn("neuestes Release ist v0.4.0", out)

    def test_missing_release_fails(self):
        code, out = self.run_claims(tag=None)
        self.assertEqual(code, 1)
        self.assertIn("kein Release", out)

    def test_domain_count_below_claim_fails(self):
        code, out = self.run_claims(domains=2199)
        self.assertEqual(code, 1)
        self.assertIn("README sagt 2,200+, tatsaechlich 2199", out)

    def test_domain_count_exactly_at_floor_passes(self):
        code, out = self.run_claims(domains=2200)
        self.assertEqual(code, 0, out)

    def test_much_higher_count_is_only_a_note(self):
        code, out = self.run_claims(domains=3000)
        self.assertEqual(code, 0, out)
        self.assertIn("HINWEIS dns-domains", out)

    def test_unknown_data_source_fails(self):
        code, out = self.run_claims(
            readme="<!-- count: unbekannt -->10+ Dinge\n")
        self.assertEqual(code, 1)
        self.assertIn("unbekannt: keine Datenquelle", out)

    def test_unreachable_data_source_fails(self):
        code, out = self.run_claims(
            source_error=urllib.error.URLError("DNS kaputt"))
        self.assertEqual(code, 1)
        self.assertIn("Datenquelle nicht lesbar", out)

    def test_invalid_json_data_source_fails(self):
        code, out = self.run_claims(
            source_error=json.JSONDecodeError("kaputt", "{", 0))
        self.assertEqual(code, 1)
        self.assertIn("Datenquelle nicht lesbar", out)

    def test_data_source_without_field_fails(self):
        code, out = self.run_claims(domains={"anders": 1})
        self.assertEqual(code, 1)
        self.assertIn("Datenquelle nicht lesbar", out)

    def test_non_numeric_count_fails(self):
        code, out = self.run_claims(domains="viele")
        self.assertEqual(code, 1)
        self.assertIn("Datenquelle nicht lesbar", out)

    def test_summary_lists_errors(self):
        summary = self.tmp / "summary.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(summary)
        self.run_claims(tag="v9.9.9")
        self.assertIn("FEHLER: decolab", summary.read_text())


class FactsTest(TempRepo):
    """fact-Marken, Messdatum, fehlende Repos und --fix."""

    module = "check_claims"
    LINK = "https://github.com/DanielEnki420/decolab\n"

    def run_main(self, readme, texts=None, repos=("decolab",), tag=None,
                 today="2026-12-31"):
        self.write("README.md", readme)

        def get_text(url):
            for part, value in (texts or {}).items():
                if part in url:
                    if isinstance(value, Exception):
                        raise value
                    return value
            raise AssertionError(f"unerwartete URL {url}")

        def public_repos():
            if isinstance(repos, Exception):
                raise repos
            return set(repos)

        with mock.patch.object(self.mod, "get_text", side_effect=get_text), \
             mock.patch.object(self.mod, "public_repos",
                               side_effect=public_repos), \
             mock.patch.object(self.mod, "latest_release", return_value=tag):
            day = datetime.date.fromisoformat(today)
            return run_quiet(lambda: self.mod.main(day))

    FACTS = ("<!-- fact: dwc-brands -->13 <!-- fact: soil-makers -->21 "
             "<!-- fact: soil-plans -->31 <!-- fact: dns-categories -->2\n"
             + LINK)
    TEXTS = {"dwc-grower": "- **13 Dünger-Marken für DWC**",
             "soil-coco": "für **21 Hersteller in 31 Plänen** (Erde)",
             "manifest.json": '{"categories": {"a": 1, "b": 2}}'}

    def test_correct_facts_pass(self):
        code, out = self.run_main(self.FACTS, self.TEXTS)
        self.assertEqual(code, 0, out)
        for name in ("dwc-brands: 13", "soil-makers: 21", "soil-plans: 31",
                     "dns-categories: 2"):
            self.assertIn(f"ok    {name}", out)

    def test_each_wrong_fact_fails(self):
        for old, new, name in (("13", "14", "dwc-brands"),
                               ("21", "20", "soil-makers"),
                               ("31", "32", "soil-plans"),
                               (">2\n", ">3\n", "dns-categories")):
            with self.subTest(name):
                code, out = self.run_main(self.FACTS.replace(old, new),
                                          self.TEXTS)
                self.assertEqual(code, 1)
                self.assertEqual(out.count("FEHLER"), 1, out)
                self.assertIn(f"FEHLER  {name}: README sagt", out)

    def test_changed_wording_in_source_fails(self):
        code, out = self.run_main(
            self.FACTS, {**self.TEXTS, "dwc-grower": "dreizehn Marken"})
        self.assertEqual(code, 1)
        self.assertIn("dwc-brands: Datenquelle nicht lesbar", out)

    def test_unreachable_fact_source_fails(self):
        code, out = self.run_main(
            self.FACTS,
            {**self.TEXTS, "soil-coco": urllib.error.URLError("weg")})
        self.assertEqual(code, 1)
        self.assertIn("soil-plans: Datenquelle nicht lesbar", out)

    def test_unknown_fact_fails(self):
        code, out = self.run_main("<!-- fact: neu -->5\n" + self.LINK)
        self.assertEqual(code, 1)
        self.assertIn("neu: keine Datenquelle", out)

    def test_measured_age_limits(self):
        for today, code_expected, word in (
                ("2026-12-31", 0, "ok    Messung"),
                ("2027-03-01", 0, "ok    Messung"),        # 60 Tage
                ("2027-03-02", 0, "HINWEIS Messung"),      # 61
                ("2027-04-30", 0, "HINWEIS Messung"),      # 120
                ("2027-05-01", 1, "neu messen"),           # 121
                ("2026-12-30", 1, "in der Zukunft")):
            with self.subTest(today):
                code, out = self.run_main(
                    "<!-- measured: 2026-12-31 -->\n" + self.LINK,
                    today=today)
                self.assertEqual(code, code_expected, out)
                self.assertIn(word, out)

    def test_invalid_measured_date_fails(self):
        code, out = self.run_main("<!-- measured: gestern -->\n" + self.LINK)
        self.assertEqual(code, 1)
        self.assertIn("Messdatum nicht lesbar: gestern", out)

    def test_missing_public_repo_fails(self):
        code, out = self.run_main(self.LINK, repos=("decolab", "enkilab"))
        self.assertEqual(code, 1)
        self.assertIn("enkilab: oeffentliches Repo fehlt im README", out)

    def test_similar_repo_name_does_not_count(self):
        code, out = self.run_main(self.LINK + self.LINK.strip() + "-alt\n",
                                  repos=("decolab", "deco"))
        self.assertEqual(code, 1)
        self.assertIn("deco: oeffentliches Repo fehlt", out)

    def test_unreadable_or_empty_repo_list_fails(self):
        for repos in (urllib.error.URLError("weg"), ()):
            with self.subTest(repr(repos)):
                code, out = self.run_main(self.LINK, repos=repos)
                self.assertEqual(code, 1)
                self.assertIn("Liste der oeffentlichen Repos", out)

    def test_public_repos_filters_and_reads_all_pages(self):
        def repo(name, **kw):
            return {"name": name, "fork": False, "archived": False,
                    "private": False, **kw}
        pages = {1: [repo(f"r{i}") for i in range(100)],
                 2: [repo("letztes"), repo("fork", fork=True),
                     repo("alt", archived=True), repo("geheim", private=True),
                     repo("DanielEnki420")]}

        def get_json(url, api=False):
            return pages[int(url.rsplit("=", 1)[1])]
        with mock.patch.object(self.mod, "get_json", side_effect=get_json):
            names = self.mod.public_repos()
        self.assertEqual(names, {f"r{i}" for i in range(100)} | {"letztes"})

    def test_fix_updates_only_versions(self):
        before = ("a <!-- release: decolab -->v0.3.1, signed\n"
                  "<!-- fact: dwc-brands -->13 v0.3.1\n")
        self.write("README.md", before)
        with mock.patch.object(self.mod, "latest_release",
                               return_value="v0.10.0"):
            run_quiet(self.mod.fix_versions)
        self.assertEqual((self.tmp / "README.md").read_text(),
                         before.replace("-->v0.3.1", "-->v0.10.0"))

    def test_fix_keeps_version_without_release(self):
        before = "<!-- release: decolab -->v0.3.1\n"
        self.write("README.md", before)
        with mock.patch.object(self.mod, "latest_release", return_value=None):
            run_quiet(self.mod.fix_versions)
        self.assertEqual((self.tmp / "README.md").read_text(), before)


# ---------------------------------------------------------------- links

class FakeResponse:
    def __init__(self, status):
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def http_error(code):
    return urllib.error.HTTPError("https://x", code, f"HTTP {code}", {},
                                  io.BytesIO(b""))


class LinksTest(TempRepo):
    module = "check_links"

    def setUp(self):
        super().setUp()
        p = mock.patch.object(self.mod.time, "sleep")
        p.start()
        self.addCleanup(p.stop)

    def external(self, outcome):
        """outcome: Status-Code, Exception oder Liste davon (pro Aufruf)."""
        seq = outcome if isinstance(outcome, list) else None

        def urlopen(req, timeout=None):
            o = seq.pop(0) if seq else outcome
            if isinstance(o, BaseException):
                raise o
            if o >= 400:
                raise http_error(o)
            return FakeResponse(o)

        with mock.patch.object(self.mod.urllib.request, "urlopen",
                               side_effect=urlopen) as m:
            state, note = self.mod.check_external("https://example.org/")
        return state, note, m.call_count

    def test_valid_link_passes(self):
        self.assertEqual(self.external(200)[0], "PASS")

    def test_head_rejected_then_get_ok_passes(self):
        self.assertEqual(self.external([405, 200])[0], "PASS")

    def test_404_fails(self):
        state, note, _ = self.external(404)
        self.assertEqual(state, "FAIL")
        self.assertIn("404", note)

    def test_410_fails(self):
        self.assertEqual(self.external(410)[0], "FAIL")

    def test_dns_error_fails(self):
        err = urllib.error.URLError(socket.gaierror(-2, "Name not known"))
        state, note, _ = self.external(err)
        self.assertEqual(state, "FAIL")
        self.assertTrue(note.startswith("None DNS:"), note)

    def test_bot_block_and_overload_are_unknown(self):
        for code in (401, 403, 429, 500, 503):
            with self.subTest(code=code):
                self.assertEqual(self.external(code)[0], "UNKNOWN")

    def test_timeout_is_unknown(self):
        for err in (TimeoutError("timed out"),
                    urllib.error.URLError(socket.timeout("timed out"))):
            with self.subTest(err=err):
                self.assertEqual(self.external(err)[0], "UNKNOWN")

    def test_flaky_404_then_ok_passes(self):
        self.assertEqual(self.external([404, 404, 200])[0], "PASS")

    def test_404_mixed_with_503_is_not_fail(self):
        # Nur bestaetigt defekt, wenn jeder Versuch eindeutig defekt war.
        state, _, _ = self.external([404, 404, 503, 503, 503, 503])
        self.assertEqual(state, "UNKNOWN")

    def run_main(self, readme, statuses):
        self.write("README.md", readme)
        self.write("assets/a.svg", "<svg/>")

        def check_external(url):
            return statuses[url], "mock"

        summary = self.tmp / "summary.md"
        os.environ["GITHUB_STEP_SUMMARY"] = str(summary)
        with mock.patch.object(self.mod, "check_external",
                               side_effect=check_external):
            code, out = run_quiet(self.mod.main)
        return code, out, summary.read_text()

    def test_main_unknown_does_not_fail_but_is_in_summary(self):
        code, out, summary = self.run_main(
            "# Titel\n[a](https://ok.example) [b](https://blocked.example)\n",
            {"https://ok.example": "PASS", "https://blocked.example": "UNKNOWN"})
        self.assertEqual(code, 0, out)
        self.assertIn("1 PASS, 0 FAIL, 1 UNKNOWN", summary)
        self.assertIn("> [!WARNING]", summary)
        self.assertIn("> - https://blocked.example", summary)

    def test_main_fail_fails(self):
        code, _, summary = self.run_main(
            "[a](https://gone.example)\n", {"https://gone.example": "FAIL"})
        self.assertEqual(code, 1)
        self.assertIn("| FAIL | https://gone.example |", summary)
        self.assertNotIn("[!WARNING]", summary)

    def test_main_internal_links(self):
        own = "https://raw.githubusercontent.com/DanielEnki420/DanielEnki420"
        code, out, _ = self.run_main(
            f"## Where the numbers come from\n"
            f"[x](#where-the-numbers-come-from) <img src=\"{own}/main/assets/a.svg\">\n",
            {})
        self.assertEqual(code, 0, out)
        for bad in ("[x](#gibt-es-nicht)\n",
                    f"<img src=\"{own}/main/assets/fehlt.svg\">\n",
                    "[x](lokal/fehlt.md)\n"):
            with self.subTest(bad=bad):
                code, out, _ = self.run_main(bad, {})
                self.assertEqual(code, 1, out)


# ----------------------------------------------------------------- repo

GOOD_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10">'
            '<rect width="10" height="10"/></svg>')
RAW = "https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/"


class RepoTest(TempRepo):
    module = "check_repo"

    def setUp(self):
        super().setUp()
        self.mod.errors.clear()
        self.write("assets/icon.svg", GOOD_SVG)
        self.write("README.md", f'<img src="{RAW}assets/icon.svg">\n')
        self.write("ok.py", "print('ok')\n")

    def run_repo(self):
        return run_quiet(self.mod.main)

    def test_clean_repo_passes(self):
        code, out = self.run_repo()
        self.assertEqual(code, 0, out)

    def test_broken_svg_xml_fails(self):
        self.write("assets/icon.svg", GOOD_SVG[:-6])
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("SVG kein gueltiges XML: assets/icon.svg", out)

    def test_svg_without_namespace_fails(self):
        self.write("assets/icon.svg", '<svg viewBox="0 0 1 1"/>')
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("SVG-Namensraum", out)

    def test_svg_without_viewbox_fails(self):
        self.write("assets/icon.svg",
                   '<svg xmlns="http://www.w3.org/2000/svg"/>')
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("ohne viewBox", out)

    def test_broken_archived_svg_fails(self):
        self.write("archiv/assets/alt.svg", "<svg")
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("archiv/assets/alt.svg", out)

    def test_missing_asset_fails(self):
        (self.tmp / "assets/icon.svg").unlink()
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("fehlende Datei: assets/icon.svg", out)

    def test_orphan_svg_fails(self):
        self.write("assets/waise.svg", GOOD_SVG)
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("nicht eingebunden: assets/waise.svg", out)

    def test_invalid_python_syntax_fails(self):
        self.write("kaputt.py", "def f(:\n    pass\n")
        code, out = self.run_repo()
        self.assertEqual(code, 1)
        self.assertIn("Python-Syntax kaputt.py", out)


# --------------------------------------------------------- reproducible

@unittest.skipUnless(shutil.which("git") and shutil.which("sh"),
                     "git und sh noetig")
class ReproducibleTest(unittest.TestCase):
    """Arbeitet auf einer Kopie mit eigenem git, das echte Repo bleibt."""

    FILES = ("theme.py", "generate_banner.py", "generate_icons.py",
             "generate_divider.py", "tools/check_reproducible.sh")

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        for rel in self.FILES:
            (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / rel, self.tmp / rel)
        shutil.copytree(REPO / "assets", self.tmp / "assets")
        git = ["git", "-c", "user.name=t", "-c", "user.email=t@t",
               "-c", "commit.gpgsign=false"]
        for cmd in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "base"]):
            subprocess.run(git + cmd, cwd=self.tmp, check=True)

    def run_script(self):
        return subprocess.run(
            ["sh", "tools/check_reproducible.sh"], cwd=self.tmp,
            capture_output=True, text=True)

    def test_unchanged_graphics_pass(self):
        r = self.run_script()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("Reproduzierbar", r.stdout)

    def test_tampered_generator_output_fails(self):
        # Generator absichtlich veraendert: andere Farbe im Banner.
        gen = self.tmp / "generate_banner.py"
        theme = self.tmp / "theme.py"
        text = theme.read_text(encoding="utf-8")
        colors = re.findall(r'"#[0-9A-Fa-f]{6}"', text)
        self.assertTrue(colors, "theme.py ohne Farbwerte?")
        theme.write_text(text.replace(colors[0], '"#123456"', 1),
                         encoding="utf-8")
        self.assertTrue(gen.exists())
        r = self.run_script()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("FEHLER", r.stdout)

    def test_hand_edited_svg_fails(self):
        # Eingecheckte Grafik von Hand veraendert und committet.
        svg = self.tmp / "assets" / "banner-dark.svg"
        svg.write_text(svg.read_text(encoding="utf-8") + "<!-- edit -->",
                       encoding="utf-8")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t",
                        "-c", "commit.gpgsign=false", "commit", "-qam", "x"],
                       cwd=self.tmp, check=True)
        r = self.run_script()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("assets/banner-dark.svg", r.stdout)


if __name__ == "__main__":
    unittest.main()

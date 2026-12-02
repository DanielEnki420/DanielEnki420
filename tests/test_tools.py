"""Correctness-Tests fuer tools/, nur Standardbibliothek, ohne Netzwerk.

    python3 -B -m unittest discover -s tests -v

Jeder Negativtest baut einen echten Fehler ein (falsche Version, zu kleine
Zahl, kaputte SVG, ...) und prueft, dass das Werkzeug ihn meldet.
"""

import contextlib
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
        self.write("README.md", readme)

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

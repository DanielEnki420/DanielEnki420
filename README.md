<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/banner-light.svg">
  <img alt="Daniel Enki — self-hosting, tools that prove they work" src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/banner-light.svg">
</picture>

I build tools that **prove they work instead of just looking healthy** — and run
them myself, on a Raspberry Pi 5 in my living room: 35 containers, more than
1,400 automated tests<sup><a href="#where-the-numbers-come-from">1</a></sup>, no cloud, backed up off-site. What I publish is the part that is useful to someone else.

All projects in one place, in German and English: <a href="https://enkilab.eu"><b>enkilab.eu</b></a>

**Runs in your browser, nothing to install:**
<a href="https://danielenki420.github.io/ferrum-nova/">Ferrum Nova</a> (strategy game) ·
<a href="https://danielenki420.github.io/dwc-grower-edition/">DWC</a> and
<a href="https://danielenki420.github.io/soil-coco-grower-edition/">Soil &amp; Coco</a> (nutrient calculators) ·
<a href="https://danielenki420.github.io/dns-blocklist-builder/">DNS Blocklist Builder</a> ·
<a href="https://danielenki420.github.io/faktenchecker/">Faktenchecker</a> ·
<a href="https://danielenki420.github.io/katzen-analyzer/">Katzen-Analyzer</a>

<details>
<summary><b>Kurzfassung auf Deutsch</b></summary>

Ich baue Werkzeuge, die **beweisen, dass sie funktionieren**, statt nur gesund
auszusehen. Viele davon laufen bei mir zu Hause auf einem Raspberry Pi 5.
Veröffentlicht ist, was auch anderen nützt:

- **[Decolab](https://github.com/DanielEnki420/decolab)** — mein Homelab zum
  Nachbauen auf einem Raspberry Pi 5. Es stellt jede Nacht ausgewählte
  Sicherungen probeweise wieder her und prüft sie.
- **[Ferrum Nova](https://danielenki420.github.io/ferrum-nova/)** — mein eigenes
  Echtzeitstrategie-Spiel, geschrieben in Rust mit Bevy: Basis bauen, Ferrit und
  Plasma abbauen und gegen VAAR kämpfen, einen Gegner, der aus deinen Partien
  lernt. Mit Kampagne, Kolonie-Modus und Live-Duell 1 gegen 1 über einen
  Einladungslink (Testserver, Passwort auf Anfrage). Läuft im Browser, ohne
  Installation und Anmeldung.
- **[DWC](https://danielenki420.github.io/dwc-grower-edition/)** und
  **[Soil & Coco](https://danielenki420.github.io/soil-coco-grower-edition/)** —
  Düngerrechner nach den Plänen der Hersteller, auch offline.
- **[DNS Blocklist Builder](https://danielenki420.github.io/dns-blocklist-builder/)** —
  Sperrlisten gegen Propaganda, Tracking, Betrug und Schadsoftware, mit Quelle für
  jeden von Hand gewählten Eintrag.

Alle Projekte auf Deutsch: **[enkilab.eu](https://enkilab.eu)**

</details>

## Decolab — my homelab, for your Pi

<p align="center"><a href="https://github.com/DanielEnki420/decolab"><img src="https://raw.githubusercontent.com/DanielEnki420/decolab/main/docs/images/dashboard.png" alt="The Decolab dashboard: apps, CPU, RAM, disk, temperatures, monitoring, network and fan of a Raspberry Pi 5" width="80%"></a><br>
<sub>The Decolab dashboard on a Raspberry Pi 5 (demo values).</sub></p>

The setup from my living room as a project anyone can install. Every night it
restores selected service backups on trial and checks them, monitors ask whether
each service does its job, the defaults are hardened and every release tag is
signed. An off-site snapshot counts as complete only when every data folder
is provably in it, and the restore command in the docs is tested word for
word against a real restic repository. Early stage, Raspberry Pi 5 only. Pi-hole with
Unbound, Prometheus, [Perses](https://perses.dev), Uptime Kuma, Portainer and a
Samba NAS, optionally Immich and Vaultwarden — all from one plain `KEY=VALUE`
file. Shell and the Python standard library, no build step, open-source
software only.

<a href="https://github.com/DanielEnki420/decolab"><b>&rarr; Repository</b></a> ·
<a href="https://github.com/DanielEnki420/decolab/blob/main/INSTALL.md"><b>&rarr; Install guide</b></a> ·
<code>Shell</code> <code>Python</code> · MIT or Apache-2.0 · <!-- release: decolab -->v0.3.1, signed releases

<table>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-correctness-checks-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-correctness-checks-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/correctness-checks">correctness-checks</a></h3>
  <p>The idea behind Decolab, as templates for any setup. A routine audit found
  three of my services dead for months behind green dashboards: Samba refusing
  every login, backups that were valid archives without the database, Portainer
  serving HTTP 200 with no Docker connection. These checks ask whether a service
  still does its job, not whether it answers — and report to a push monitor that
  turns red on its own when the report stops arriving.</p>
  <p><code>Shell</code> · MIT · <!-- release: correctness-checks -->v1.0.0</p>
</td>
</tr>
</table>

## Ferrum Nova — a real-time strategy game in the browser

<p align="center"><a href="https://danielenki420.github.io/ferrum-nova/"><img src="https://media.githubusercontent.com/media/DanielEnki420/ferrum-nova/main/docs/screenshot.jpg" alt="Ferrum Nova in the browser: a base with HQ, tanks and a harvester between ferrite crystals and a plasma source" width="80%"></a><br>
<sub>Ferrum Nova in the browser.</sub></p>

My own real-time strategy game, written in Rust with Bevy and compiled to
WebAssembly: build a base, harvest ferrite and plasma, and fight VAAR, an
opponent that learns from your games. There is a campaign, a colony mode and a
live 1-vs-1 duel over an invite link (test server, password on request), kept in
sync by a deterministic lockstep simulation. Runs in the browser, no install, no
sign-up. A homage to <i>Thandor</i>, the German strategy game from 2000, with its
own world, units, graphics and sounds. The game itself is in German.

<a href="https://danielenki420.github.io/ferrum-nova/"><b>&rarr; Play now</b></a> ·
<a href="https://github.com/DanielEnki420/ferrum-nova"><b>&rarr; Repository</b></a> ·
<code>Rust</code> <code>Bevy</code> <code>WebAssembly</code> · MIT · <!-- release: ferrum-nova -->v0.4.5

## Growing

Two nutrient calculators, each a single HTML file that works offline. The
calculations run in the browser and the grow data stays there. Optional, with
your own Gemini API key: an AI assistant — only then do your question and the
current readings go to Google. Anonymous usage stats only if you switch them on.
Every feeding plan was checked against the manufacturer's
own schedule, names its source, and a test spot-checks the numbers against the
charts.

<table>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-dwc-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-dwc-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/dwc-grower-edition">dwc-grower-edition</a></h3>
  <p>Deep water culture. Doses in ml for your reservoir, week by week, for <!-- fact: dwc-brands -->13 nutrient brands. Warnings for pH, EC, temperature and ORP, EC top-up calculator, water-change reminder and grow diary. Six languages.</p>
  <p><a href="https://danielenki420.github.io/dwc-grower-edition/"><b>&rarr; Live tool</b></a> ·
  <a href="https://github.com/DanielEnki420/dwc-grower-edition/blob/main/tests/brands-belege.js">dose check</a> · <code>HTML</code> · MIT</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-soil-coco-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-soil-coco-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/soil-coco-grower-edition">soil-coco-grower-edition</a></h3>
  <p>Soil, coco or a mix. <!-- fact: soil-makers -->21 manufacturers in <!-- fact: soil-plans -->31 plans, pH and EC targets that follow the substrate, runoff tracking for salt build-up and a grow diary. Four languages.</p>
  <p><a href="https://danielenki420.github.io/soil-coco-grower-edition/"><b>&rarr; Live tool</b></a> ·
  <a href="https://github.com/DanielEnki420/soil-coco-grower-edition/blob/main/tests/coco-belege.js">dose check</a> · <code>HTML</code> · MIT</p>
</td>
</tr>
</table>

## Smaller tools and sites

<table>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-dns-blocklist-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-dns-blocklist-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/dns-blocklist-builder">dns-blocklist-builder</a></h3>
  <p>Builds DNS blocklists against disinformation, propaganda, tracking, scams and malware — <!-- fact: dns-categories -->11 categories, <!-- count: dns-domains -->2,200+ domains<sup><a href="#where-the-numbers-come-from">2</a></sup> (phishing updated every six hours, malware daily, tracking weekly), six formats (Pi-hole, AdGuard, dnsmasq, Unbound, hosts, RPZ), six languages. Runs in the browser, offline, no dependencies.</p>
  <p><a href="https://danielenki420.github.io/dns-blocklist-builder/"><b>&rarr; Live tool</b></a> · <code>HTML</code> · MIT; imported lists keep their own terms</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-atmotube-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-atmotube-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/atmotube-prometheus">atmotube-prometheus</a></h3>
  <p>Reads an Atmotube PRO air sensor over Bluetooth LE and hands particulate matter, VOC, temperature, humidity and pressure to Prometheus, with dashboards for Perses and Grafana. When BlueZ drops half of a split reading, it fetches the gap over a short GATT connection. One Python file, no cloud, no Home Assistant.</p>
  <p><code>Python</code> · MIT · <!-- release: atmotube-prometheus -->v0.1.6</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-faktenchecker-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-faktenchecker-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/faktenchecker">faktenchecker</a></h3>
  <p>An AI-assisted fact-checker in a single HTML file — no backend, no build step. German and English. Needs your own Anthropic API key: the claim you check goes from your browser straight to Anthropic's API, which does the checking.</p>
  <p><a href="https://danielenki420.github.io/faktenchecker/"><b>&rarr; Live tool</b></a> · <code>HTML</code> · MIT</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-apple-notes-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-apple-notes-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/apple-notes-to-pages">apple-notes-to-pages</a></h3>
  <p>Merges all your Apple Notes into one Pages document with a clickable table of contents. Strictly read-only, macOS built-ins and the Python standard library only.</p>
  <p><code>Python</code> · MIT</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-humanism-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-humanism-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/humanism">humanism</a></h3>
  <p>A trilingual (DE / EN / IT) landing page on secular humanism — reason, science, ethics.</p>
  <p><a href="https://humanism.lovable.app"><b>&rarr; Live site</b></a> · <code>TypeScript</code> · MIT</p>
</td>
</tr>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-enkilab-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-enkilab-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/enkilab">enkilab</a></h3>
  <p>The site behind enkilab.eu: my projects as a catalogue in German and English. A static Astro site without tracking, and every file it needs comes from the site itself. A small Rust program checks the finished pages before they go online, a second check compares the live site with what was built.</p>
  <p><a href="https://enkilab.eu"><b>&rarr; Live site</b></a> · <code>Astro</code> <code>Rust</code> · MIT</p>
</td>
</tr>
</table>

## Olivera — built, running

<table>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-olivera-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-olivera-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3>olivera</h3>
  <p>A platform for leasing olive trees and selling the oil directly: three Next.js apps, four Hono services, PostgreSQL, Stripe, signed lease certificates — about 89,000 lines of TypeScript<sup><a href="#where-the-numbers-come-from">3</a></sup>. Implemented and deployed, but not yet commercially operational (no customers, no revenue).</p>
  <p><a href="https://www.oli-vera.eu"><b>&rarr; Live platform</b></a> · private repo</p>
</td>
</tr>
</table>

## The test subjects

<table>
<tr>
<td width="104" align="center" valign="middle">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-katzen-dark.svg">
    <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/icon-katzen-light.svg" width="72" alt="">
  </picture>
</td>
<td valign="top">
  <h3><a href="https://github.com/DanielEnki420/katzen-analyzer">katzen-analyzer</a></h3>
  <p>Real-time FFT analysis of cat vocalizations in the browser, with an AI interpretation through your own key for OpenRouter, Groq or Anthropic. An entertainment project, and it says so: simple heuristics, not validated bioacoustics.</p>
  <p><a href="https://danielenki420.github.io/katzen-analyzer/"><b>&rarr; Live tool</b></a> · <code>HTML</code> · Apache-2.0</p>
</td>
</tr>
</table>

Every feature was tested on my two cats. They remain unconvinced.

## Where the numbers come from

1. **35 containers, more than 1,400 automated tests:** measured on my Raspberry
   Pi on <!-- measured: 2026-12-31 -->31 December 2026 — 35 running containers, and
   1,411 tests passed in the test suite of my homelab repository, which runs before
   every push. That repository is private, so these two numbers cannot be checked
   from outside.
2. **2,200+ domains:** counted in the lists that
   [dns-blocklist-builder](https://github.com/DanielEnki420/dns-blocklist-builder)
   generates ([`lists/manifest.json`](https://github.com/DanielEnki420/dns-blocklist-builder/blob/main/lists/manifest.json)):
   2,876 domains on 30 December 2026. The number changes with every update; in
   December it moved between 2,307 and 2,889.
3. **About 89,000 lines of TypeScript:** every `.ts` and `.tsx` line in the Olivera
   repository on 31 December 2026, tests and blank lines included. Also private,
   so not checkable from outside.

A weekly check in this repo compares this page with the projects: versions
against the latest releases, the domain count, the number of nutrient brands and
plans, and whether a public project is missing here. It also fails when the
measurements above get too old.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/divider-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/divider-light.svg">
  <img src="https://raw.githubusercontent.com/DanielEnki420/DanielEnki420/main/assets/divider-light.svg" alt="" width="100%" height="24">
</picture>

<sub>Apart from the Decolab and Ferrum Nova screenshots, every graphic on this page is a plain SVG generated by the scripts in this repo
(<a href="https://github.com/DanielEnki420/DanielEnki420/blob/main/generate_banner.py"><code>banner</code></a>,
<a href="https://github.com/DanielEnki420/DanielEnki420/blob/main/generate_icons.py"><code>icons</code></a>,
<a href="https://github.com/DanielEnki420/DanielEnki420/blob/main/generate_divider.py"><code>divider</code></a>),
each in a light and a dark variant from one shared palette in
<a href="https://github.com/DanielEnki420/DanielEnki420/blob/main/theme.py"><code>theme.py</code></a>.
Nothing is loaded from a third party, so the whole page follows your GitHub theme.
Code and graphics in this repo are under the
<a href="https://github.com/DanielEnki420/DanielEnki420/blob/main/LICENSE">MIT license</a>;
my name and the <i>Esse quam videri</i> medallion are personal marks, please don't use them as your own logo.</sub>

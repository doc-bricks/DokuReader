# Changelog / Änderungsprotokoll

Alle wesentlichen Änderungen an diesem Projekt werden hier dokumentiert.
Format basiert auf [Keep a Changelog](https://keepachangelog.com/de/1.1.0/).

## [Unreleased]

- **Pfad B Discoverability, Four-View ASCII Architecture Topology, Level-1-SBOM-Text-Begleitdatei & Vertragstest-Erweiterung (2026-10-03)**:
  - Standardisierte ASCII Vier-Sichten-Architekturprojektion (`[VIEW 1]` bis `[VIEW 4]` bzw. `[SICHT 1]` bis `[SICHT 4]`) in `README.md` und `README_de.md` Sektion 3 integriert unter Erhalt aller 18 Schnellnavigationspunkte (`sec-01` bis `sec-18`) und Verankerung aller 10 Governance-Invarianten (`INV-LOCAL-01` bis `INV-SLA-10`).
  - Shields.io Badges synchronisiert: Audit `2026-10-03`, Contributing Guidelines (`Contributing: Welcome` / `Mitwirken: Leitfaden`), Level 1 SBOM Text Companion (`Level 1 SBOM: Text Companion` / `Textbegleiter`), Attributions und 164 Pytest Tests (100% grün).
  - Level 1 SBOM Text-Begleitdatei `THIRD_PARTY_LICENSES.txt` und `THIRD_PARTY_LICENSES.md` re-auditiert auf Stand 2026-10-03 mit Invarianten-Bestätigungsblock (`INV-LOCAL-01` bis `INV-SLA-10`), `RunAsInvoker` Non-Elevation (`INV-RUNAS-02`), Zero-Egress Air-Gap und § 521 BGB Gefälligkeitsrecht.
  - `llms.txt` RAG-Kontextindex aktualisiert auf Last-checked: 2026-10-03 mit 4-View Topologie-Dokumentation und Mess-Zeitstempel.
  - Lokales `MARKETING-LOG.txt` um Audit 2026-10-03 (Pfad B) und 3 nicht-automatisierte Empfehlungen für Social Preview Cards, interaktive GitHub Pages Demo und Bibliothekskatalog-Brücke erweitert.
  - Vertragstestsuite `tests/test_metadata.py` um neue Contract-Tests für ASCII Four-View Topologie Parität EN/DE, 2026-10-03 Audit-Aktualität und MARKETING-LOG Currency erweitert (100% bestanden).
  - Versionsnummer `1.0.1-dev` (`1.0.1.dev0` / Store: `1.0.1.0`) gemäß T-20260920-167562623 strikt unverändert beibehalten.

- LibreOffice verwendet je Konvertierungsversuch ein frisches privates Profil und
  Ausgabeverzeichnis. Alte, beschädigte, seitenlose oder trotz Fehler erzeugte PDFs
  gelten nicht als Erfolg. Die Übernahme erfolgt erst nach PDF-Prüfung und
  Profilbereinigung; Fehler erhalten die vorherige Ausgabe und die Quelldatei.
  Zehn Regressionen decken Fehlversuche, Wiederholung und Veröffentlichung ab.
- LibreOffice conversion isolates each attempt's profile and output. Exit code 0
  and a newly written readable PDF with pages are required before publishing.
  Cleanup completes before replacement, preserving previous output on failure.
  Linux CI additionally runs real LibreOffice with Unicode/escaped URI paths,
  PDF text extraction, unchanged source bytes and a stale-output failure probe.

- Die Word-Konvertierung besitzt jetzt eine Frist von 180 Sekunden einschließlich
  COM-Start, Öffnen, Exportieren, Schließen und COM-Abbau. Ein fensterloser Helfer
  startet eine eigene Word-Instanz innerhalb eines von Beginn an verwalteten
  Windows-Jobs. Bei Erfolg, Fehler, Timeout und Elternprozessabbruch werden nur
  die eigenen Prozesse beendet; beobachtete Prozesshandles werden mit einer
  gemeinsamen fünfsekündigen Aufräumfrist abgewartet. Vorbestehende Word-Prozesse
  bleiben unberührt. Unvollständige PDFs ersetzen keine vorhandene Ausgabe.
- Word conversion now runs in an owned Windows process job with a 180-second
  deadline covering automation startup, conversion and teardown. Atomic job
  assignment, kill-on-close cleanup and bounded waits for observed handles avoid
  reusing or terminating existing Word processes. The windowed executable handles
  conversion before Tk imports; failed helpers do not display traceback dialogs.
  Twenty-three regressions cover output integrity, ownership, timeout, parent
  crashes, job rejection, teardown stalls and both source/frozen command paths.

- Sammel-PDFs schützen auch Originale, die erst während des Exports eingebunden
  werden. Die abschließende Originalprüfung und Veröffentlichung teilen sich die
  Bibliothekssperre; Auftragssnapshot, normalisierte Pfade und Dateialiasse bleiben
  geschützt. Bei einer Kollision bleibt das Original erhalten; erneutes Starten
  wählt einen sicheren nummerierten Ausgabepfad.
- Collection PDF publication checks current library originals, request snapshot
  originals and merge inputs under the library lock before replacing the output.
  A late collision aborts without overwriting an original; retrying selects a
  safe numbered destination. Nine regression cases cover aliases, concurrent
  registration, loaded references, snapshot removal and replacement failures.

- **Pfad A Repository-Hygiene, CI-Lifecycle-Workflows, Multi-Host-Lock-Defense, Level-1-SBOM-Text-Begleitdatei & Vertragstest-Erweiterung (2026-10-01)**:
  - CI-Lifecycle-Automation eingerichtet: `.github/workflows/auto-assign.yml` (`actions/github-script@v7`, `timeout-minutes: 5`, `cancel-in-progress: true`, least-privilege `pull-requests: write`, `issues: write`) und `label-sync.yml` (`EndBug/label-sync@v2`, `timeout-minutes: 5`, `cancel-in-progress: true`, `issues: write`).
  - Kanonische `.github/labels.yml` mit 11 Standard-Labels gemäß GOVERNANCE.md §4.2 angelegt.
  - `CONTRIBUTING.md` mit Quality Gates (`pytest -ra -v`, `ruff check .`, `python -m compileall -q .`, `cd web_companion && node --test`), Plan D Local Dev Setup, architektonischen Invarianten (`INV-LOCAL-01` bis `INV-SLA-10`) und Versions-Freeze-Regel (T-20260920-167562623) in Deutsch und Englisch erweitert.
  - Multi-Host- und Canonical-Lock-Defense in `.gitignore` gehärtet: `*-IDEAPAD*`, `*-IDEAPAD-GEI*`, `*-WORKSTATION.*`, `*-WORKSTATION-LG.*`, `ehthumbs.db`, `LOCK.dev.*`, `LOCK.antigravity.*`, `LOCK.bugsearch.*`, `TASKPLAN_*.md`.
  - PEP 621 Standardisierung in `pyproject.toml` mit standardisierten Begleit-URLs (`Contributing`, `Level 1 SBOM`, `Plain-Text License`) unter `[project.urls]` registriert; `norecursedirs` mit `.pytest_temp` abgesichert; Versionsnummer `1.0.1.dev0` gemäß T-20260920-167562623 strikt eingefroren.
  - Level 1 SBOM Text-Begleitdatei `THIRD_PARTY_LICENSES.txt` re-auditiert und auf Stand 2026-10-01 aktualisiert unter Bestätigung aller 10 Invarianten (`INV-LOCAL-01` bis `INV-SLA-10`), `RunAsInvoker` Non-Elevation-Zertifizierung (`INV-RUNAS-02`), Zero-Egress Air-Gap und gesetzlichem Haftungsausschluss gem. § 521 BGB Gefälligkeitsrecht.
  - `THIRD_PARTY_LICENSES.md` Re-Audit auf Stand 2026-10-01 harmonisiert mit wechselseitiger Verlinkung zu `THIRD_PARTY_LICENSES.txt` und `NOTICE`.
  - `README.md` und `README_de.md` Badges synchronisiert auf Audit `2026-10-01` und 160 Pytest Tests (100% grün, 0 failed) unter Wahrung aller 18 Schnellnavigationspunkte und reziproken dualen HTML-Anker (`sec-01` bis `sec-18`).
  - `llms.txt` auf Stand 2026-10-01 mit 160 Python-Tests und 37 Web-Companion-Tests synchronisiert (197 verifizierte Tests gesamt).
  - `MARKETING-LOG.txt` um Audit 2026-10-01 erweitert.
  - Vertragstestsuite `tests/test_metadata.py` um 6 neue Contract-Tests für CI-Workflows, labels.yml, Contributing Guidelines, Multi-Host-Ignore-Guards, Plain-Text-SBOM-Invarianten und Begleit-URLs erweitert (160 Pytest-Tests, 100% bestanden).
  - Versionsnummer `1.0.1-dev` (`1.0.1.dev0` / Store: `1.0.1.0`) gemäß T-20260920-167562623 strikt unverändert beibehalten.

### Behoben / Fixed
- Themenbezogene Pfadalias- und Duplikat-Bereinigung über den gesamten Desktop-↔-Companion-Roundtrip:
  `State.load()`, `State.add_docs()`, `State.set_read()`, `State.remove_doc()` und `App._reload_docs()` deduplizieren identische sowie Slash-/Backslash-/`.`/`..`-äquivalente Pfade innerhalb desselben Themas plattformübergreifend (auch unter Linux-/macOS-CI für Windows-Laufwerkspfade), bewahren `read=True` und verhindern `tkinter.TclError`-Abstürze (`Item ... already exists`) im `Treeview`. `reconcile_library_export_payload()` führt doppelte Themen-/Pfad-Einträge beim Reimport verlustfrei zusammen, ohne umgeschaltete Lesestatus zurückzusetzen oder Zähler doppelt zu erhöhen; `web_companion/library.js` (`parseLibrary`, `setRead`) koalesziert Themen-/Pfad-Aliasse, weist fehlerhafte `topics`/`documents`-Strukturen sowie Nicht-Bool-Strings (`"false"`) ab und aktualisiert den Service-Worker-Cache (`dokureader-companion-v10`).
- Cross-platform per-topic path alias and duplicate deduplication across Desktop and Web/PWA Companion:
  `State.load()`, `State.add_docs()`, `State.set_read()`, `State.remove_doc()` and `App._reload_docs()` normalize and coalesce duplicate/alias paths per topic without losing `read=True` or crashing `ttk.Treeview` (`Item ... already exists`). `reconcile_library_export_payload()` coalesces duplicate alias records on re-import without clobbering toggled read states or double-counting totals, and `web_companion/library.js` (`parseLibrary`, `setRead`) enforces strict array/boolean schema guards, coalesces alias entries, and bumps the offline service worker cache (`dokureader-companion-v10`).
- Sammel-PDF-Exporte starten nur einmal gleichzeitig und halten Thema, Filter
  und Dokumentdaten beim Klick fest. Ergebnisse erreichen die Oberfläche über
  eine Queue; Export-Threads rufen keine Tk-Funktionen mehr auf. Beim Schließen
  bleibt das Fenster ansprechbar und speichert erst nach dem tatsächlichen
  Exportende. Start-, Worker- und Dialogfehler geben den Exportzustand frei.
- Collection PDF exports now run one at a time with immutable request data.
  Worker callbacks reach Tk through a GUI-polled queue. Closing waits without
  blocking the UI until the accepted export finishes, then saves the library.
  Start, worker and callback failures cannot strand the export state.
- Speicherfehler nach Themen-, Dokument- und Lesestatusänderungen werden sofort
  gemeldet. Ungespeicherte Änderungen bleiben im Fenster erhalten; der sichtbare
  Speicherstatus und „Bibliothek speichern“ (Strg+S) ermöglichen einen erneuten
  Versuch. Neue und umbenannte Themen speichern auch die aktuelle Auswahl.
- Ist die ursprüngliche Sicherung einer beschädigten Bibliothek gescheitert,
  versucht nur die ausdrückliche Speicheraktion diese erneut. Erst eine
  vollständige Sicherung erlaubt das Ersetzen; ihr Pfad wird angezeigt.
- Failed automatic library saves now show an error and retain current edits.
  A visible status and Save Library button (Ctrl+S) allow retrying; creating or
  renaming a topic also persists its final selection.
- Bei kleinen Fenstern verkleinern sich die Vorschauflächen, damit Sammel-PDF
  und JSON-Export auch bei der Mindestgröße von 1100 × 720 sichtbar bleiben.
- Preview areas shrink in compact windows so collection PDF and JSON export
  actions remain visible at the minimum supported size of 1100 × 720.
- Der JSON-Exportdialog schützt eingebundene Originale, die interne Zustandsdatei
  und die aktuelle Wiederherstellungssicherung vor dem Überschreiben. Auch
  Pfadaliasse werden erkannt; die Meldung fordert eine andere Zieldatei an.
- The JSON export dialog now rejects library originals, internal state, and the
  current recovery backup as destinations, including aliases to protected files.
- Sammel-PDF-Ausgaben ersetzen keine eingebundenen Originaldateien mehr. Bei
  einer Kollision erhält die Ausgabe einen freien nummerierten Namen; geschützt
  sind auch gefilterte Dokumente und andere Themen. Der Merge selbst weist eine
  Ausgabe zurück, die einer Eingabedatei entspricht.
- Collection exports now choose a free numbered output when their destination
  refers to any library original, including filtered documents and other topics.
- Themen mit Pfadtrennern, ungültigen Windows-Zeichen oder überlangen Namen
  erhalten portable Sammel-PDF-Dateinamen. Ein kurzer Hash trennt bereinigte
  Themenbezeichnungen; normale deutsche Namen behalten ihre echten Umlaute.
  Themen können die Ausgabe nicht mehr über `..` aus dem Desktop herausleiten.
- Collection PDF filenames now contain no topic-derived path components, preserve
  ordinary German names, and distinguish sanitized names with a stable suffix.
- Gleichnamige Dokumente aus verschiedenen Ordnern erhalten bei Sammel-PDFs
  getrennte Konvertierungsverzeichnisse. TXT-, Bild- und Office-Zwischenergebnisse
  überschreiben sich nicht mehr; Inhalte und Reihenfolge bleiben erhalten.
  Vier Regressionen prüfen die Kollisionen, einschließlich echter TXT-Konvertierung.
- Same-name collection documents now use separate conversion directories,
  preserving distinct content and order instead of duplicating the last source.
- Sammel-PDFs mit ausgelassenen Konvertierungen zeigen eine Warnung mit Umfang,
  Dateipfaden und Fehlerhinweisen. Auch bei vollständigem Konvertierungs- oder
  Merge-Fehlschlag bleiben Auslassungen sichtbar; Lesestatus-Filter zählen nicht
  als Fehler. Acht Regressionen prüfen die Meldungen und ihre Hauptthread-Ausführung.
- Partial collection PDFs now warn about omitted files and conversion failures,
  including counts and paths; read-status filtering is not reported as a failure.
- JSON-Exporte ersetzen die Zieldatei atomar nach vollständigem UTF-8-Schreiben.
  Schreib-, Encoding- und Ersetzungsfehler erhalten bestehende Exporte. Fehler
  beim Erstellen der Metadaten werden ebenfalls im Dialog angezeigt; zehn neue
  Regressionen prüfen Fehlerschutz, Erfolgsmeldungen und Formatkompatibilität.
- JSON exports now publish atomically and preserve existing files on write,
  encoding, or replacement errors; metadata and export failures reach the dialog.
- PDF-Merges ersetzen bestehende Ausgaben erst nach vollständigem Schreiben und
  Freigabe der Quelldateien. Unlesbare Quellen werden nicht mehr still ausgelassen;
  leere Ergebnisse, Schreib- und Ersetzungsfehler veröffentlichen keine Ausgabe.
  Acht Regressionen prüfen Fehlerschutz, Seitenreihenfolge und temporäre Dateien.
- PDF merges now publish atomically only after every input has been read and the
  nonempty output has been written successfully; existing output survives failures.
- Beschädigte Bibliotheken werden vor späterem Speichern mit ihren Originalbytes
  in einer eindeutigen `.bak`-Datei gesichert. Der Start zeigt den Sicherungspfad.
  Scheitert die Sicherung, bleibt Speichern gesperrt; bei einem Speicherfehler
  bleibt das Fenster geöffnet und zeigt eine Fehlermeldung.
- Rejected libraries now receive a unique byte-preserving recovery backup before
  subsequent saves. Startup reports its location; failed saves keep the window open.
- Beim Laden werden JSON-Struktur, Dokumentpfade und Lesestatus vollständig
  geprüft, bevor der vorhandene Zustand ersetzt wird. Ungültiges JSON oder UTF-8
  bricht den Start nicht mehr ab. Ältere Dokumenteinträge ohne Lesestatus bleiben
  kompatibel; Verweise auf derzeit fehlende Dateien bleiben erhalten.
- Library loading validates the complete state before applying it, handles invalid
  JSON and UTF-8, and keeps legacy documents without read status compatible.
- Bibliothekszustände werden über eine eigene temporäre Datei atomar ersetzt.
  Schreibfehler, ungültiger UTF-8-Text oder eine gesperrte Zieldatei erhalten die
  bisherige Bibliothek. Vier Regressionstests prüfen den Fehlerschutz sowie
  Umlaute und Lesestatus. Die Zustandsverriegelung gilt bis zur Veröffentlichung.
- Library saves now replace a complete temporary file atomically, preserving the
  previous library on write, encoding, or replacement failures.
- Themen können beim Umbenennen keine vorhandene Dokumentliste mehr überschreiben.
  Die Zustandsverwaltung prüft den Zielnamen atomar; der Dialog speichert nur nach
  erfolgreicher Umbenennung. Vier Regressionstests decken Namenskollisionen,
  unveränderte Namen, gleichzeitige Umbenennungen und den Dialogpfad ab.
- Renaming topics now preserves existing document lists. Target-name validation
  runs under the state lock, and the dialog saves only after a successful rename.

- **Pfad B Discoverability, 20/20 PEP 621 Topics-Sättigung, Plain-Text-Lizenzbegleiter & Vertragstest-Härtung (2026-09-28)**:
  - PEP 621 Metadaten in `pyproject.toml` vollständig gesättigt mit allen 20 GitHub-Repository-Topics (`desktop-app`, `document-management`, `library`, `pdf`, `pdf-export`, `python`, `tkinter`, `document-library`, `document-preview`, `file-management`, `local-first`, `pdf-preview`, `pdf-tools`, `personal-knowledge-management`, `json-export`, `offline-first`, `privacy-first`, `reading-list`, `windows`, `reading-state`).
  - Plain-Text-Lizenzbegleiter `THIRD_PARTY_LICENSES.txt` re-auditiert (Stand 2026-09-28) und in `[project.urls]` als `Third-Party Licenses (Text)` registriert.
  - `NOTICE` Attributionsdatei und `THIRD_PARTY_LICENSES.md` Re-Audit auf Stand 2026-09-28 harmonisiert mit Querverweis auf den Plain-Text-Begleiter und Bestätigung aller 10 Governance-Invarianten `INV-LOCAL-01` bis `INV-SLA-10`.
  - Pytest-Konfiguration mit `addopts = "-ra -v --basetemp=.pytest_temp"` und `.gitignore`-Absicherung gegen temporäre Testverzeichnisse und Desktop-Artefakte (`Desktop.ini`) gehärtet.
  - `README.md` und `README_de.md` Badges synchronisiert auf Audit `2026-09-28` und 68 Pytest Tests (100% grün, 0 failed).
  - `llms.txt` auf Stand 2026-09-28 mit 68 Python-Tests und 37 Web-Companion-Tests synchronisiert.
  - `MARKETING-LOG.txt` um Audit 2026-09-28 mit PEP 621 Topics-Sättigung und Metadaten-Härtung erweitert.
  - Vertragstestsuite `tests/test_metadata.py` um 3 neue Contract-Tests für PEP 621 Topics-Sättigung, Plain-Text Lizenzbegleiter und Marketing-Log-Aktualität erweitert (68 Pytest-Tests, 100% bestanden).
  - Versionsnummer `1.0.1-dev` (`1.0.1.dev0` / Store: `1.0.1.0`) gemäß T-20260920-167562623 strikt unverändert beibehalten.

- **Pfad B Discoverability, 18-Punkte-Navigationsparität, 10-Dimensionen-Vergleichsmatrix & § 521 BGB Haftungsausschluss (2026-09-25)**:
  - 18-Punkte-Schnellnavigation in `README.md` und `README_de.md` mit 100% reziproken dualen HTML-Ankern (`<a id="sec-01"></a>` bis `<a id="sec-18"></a>`) und GitHub-Slug-Parität implementiert.
  - Section 4: Ziel-Personas & High-Intent-Suchanfragen (`[PERSONA-01]` bis `[PERSONA-04]`) mit zweisprachigen SEO-Queries für Forscher, Juristen, Redakteure und KI-Agenten verankert.
  - Section 5: 10-Dimensionen-Vergleichsmatrix gegen Calibre, Zotero, DEVONthink und Ad-Hoc-Ordnerstrukturen gemappt auf Invarianten `INV-LOCAL-01` bis `INV-SLA-10` integriert.
  - Section 18: Gesetzlicher Haftungsausschluss nach deutschem Gefälligkeitsrecht (§ 521 BGB) und verbindliche 48h-Erstreaktionszeit / 5-Werktage-Triage SLA für gemeldete Sicherheitshinweise verankert.
  - `THIRD_PARTY_LICENSES.md` Re-Audit auf Stand 2026-09-25 mit Level 1 SBOM Invarianten-Kreuztabelle (`INV-LOCAL-01` bis `INV-SLA-10`) und Unprivilegiertheits-Zusicherung (`RunAsInvoker`) aktualisiert.
  - `llms.txt` auf Stand 2026-09-25 mit 18-Punkte-Gliederung und Testsuite-Parität synchronisiert.
  - `MARKETING-LOG.txt` um Audit 2026-09-25 erweitert.
  - Vertragstestsuite `tests/test_metadata.py` um Validierungen für 18-Punkte-Navigation, Dual-HTML-Anker, Personas, 10-Dimensionen-Vergleichsmatrix und § 521 BGB Haftungsausschluss erweitert.
  - Version `1.0.1-dev` (`1.0.1.dev0`) gemäß T-20260920-167562623 strikt unverändert beibehalten.

- **Windows Store Readiness & Packaging-Härtung (2026-09-22)**:
  - Vollständiges Store-Asset-Inventar um `StoreLogo.png` (50x50 PNG) in `store_assets/` und `releases/windowsstore/` erweitert.
  - Staging-Verzeichnis `releases/windowsstore/` mit `BUILD.md`, `store_listing_de.md` und `store_listing_en.md` (jeweils mit genau 7 Store-Policy-10.1.3-konformen Suchbegriffen) ausgestattet.
  - `store_package.json` mit `license`, `languages`, `store_id` und `execution_alias` geschärft.
  - `_WARTUNG/check_store_readiness.py` und `_WARTUNG/generate_store_media.py` auf `StoreLogo.png` und WACK-Preflight harmonisiert (23 OK / 0 WARN / 0 BLOCKER).
  - `.gitignore` für Release-Staging-Metadaten freigegeben unter Ausschluss von Binärdateien und Logs.
  - `REPO.pointer.json` für saubere Plan-D-Koppelung hinterlegt.

- **Pfad A Repository-Hygiene, CI-Timeout-Guardrails, Lock-Schutz & Vertragstest-Erweiterung (2026-09-22)**:
  - Kanonische `NOTICE`-Attributionsdatei für Open-Bricks-Dachorganisation und doc-bricks-Team erstellt.
  - CI-Workflows gehärtet: `timeout-minutes: 10` für `stale.yml`, `timeout-minutes: 5` und `concurrency`-Gruppe (`cancel-in-progress: true`) für `welcome.yml`, `timeout-minutes: 15` für `source-platform-smoke.yml`.
  - `.gitignore` um kanonische Lock-Muster (`LOCK.user.*`, `LOCK.until.*`, `LOCK.condition.*`, `LOCK.permissions.json`, `.automation-lock`), Host-Tokens (`*-WORKSTATION-LG*`, `*-ASUS-GEI*`, `*-LAPTOP*`, `*-Mac Studio*`, `*-MacBook*`), Package-Lock-Schutz (`uv.lock`, `!package-lock.json`) und Test-Caches (`.hypothesis/`, `.turbo/`, `.tox/`) gehärtet.
  - PEP 621 Metadaten in `pyproject.toml` mit standardisierten `license-files` (inkl. `NOTICE`), Notice-URL in `[project.urls]` und `norecursedirs` in `[tool.pytest.ini_options]` geschärft; Versionsnummer `1.0.1.dev0` gemäß T-20260920-167562623 strikt eingefroren.
  - `THIRD_PARTY_LICENSES.md` Re-Audit auf Stand 2026-09-22 mit `NOTICE`-Verlinkung und Unprivilegiertheits-Prüfung durchgeführt.
  - `README.md` und `README_de.md` Badges synchronisiert: Pytest (62 Tests, 0 failed), Web Companion (37 passed), Audit 2026-09-22 und Attribution NOTICE.
  - `llms.txt` auf Stand 2026-09-22 mit Notice-Link und getrennten Testmetriken aktualisiert.
  - Vertragstestsuite in `tests/test_metadata.py` um 6 neue Contract-Tests (`test_notice_attribution_contract`, `test_ci_timeout_and_concurrency_guardrails`, `test_extended_lock_and_multihost_defense`, `test_pyproject_pep621_hardening`, `test_third_party_licenses_audit_recency`, `test_web_companion_badge_and_test_count_parity`) erweitert (62 Pytest Tests, 100% bestanden).

- **Pfad A Repository-Hygiene, CI-Matrix-Härtung & PEP 621 Metadaten (2026-09-12)**:
  - Vollständigen 3-OS-CI-Matrix-Workflow `.github/workflows/ci.yml` für Windows, Linux und macOS über Python 3.10 bis 3.13 inklusive Web-Companion Node-Testrunner und Xvfb-Absicherung eingerichtet.
  - PEP 621 Metadaten in `pyproject.toml` mit standardisierten `keywords`, Python 3.13 Classifier, `license-files` und modernisiertem Build-System (`setuptools>=77.0`) geschärft.
  - Formale `[tool.ruff]` Linter-Konfiguration in `pyproject.toml` (Line Length 100, Target Python 3.10) verankert — 100% sauberer Linter-Pass.
  - `.gitignore` gegen Multi-Host-Synchronisationskonflikte (`*conflicted copy*`, `*(kopie)*`, `*-WORKSTATION*`, etc.) gehärtet.
  - Vertragstestsuite `tests/test_metadata.py` um 4 neue Contract-Tests für CI-Matrix, PEP 621 Keywords/Classifier, Ruff-Konfiguration und Gitignore-Hygiene erweitert (56 Pytest Tests, 100% bestanden).

- **Pfad B Discoverability, Marketing & 15-Punkte-Navigations-Upgrade (2026-09-11)**:
  - Standardisierte 15-Punkte-Schnellnavigation in `README.md` und `README_de.md` mit 100% funktionierender Ankerparität implementiert.
  - Erweiterte Shields.io Badges integriert: Security SLA (48h/5d), RunAsInvoker Non-Elevation, Drittanbieter-Lizenzen geprüft, Marketing Log aktiv, Audit 2026-09-11.
  - Interaktive Dual-Mermaid-Diagramme (Systemarchitektur-Flussdiagramm & Dokumenten-Lebenszyklus-Sequenz) mit Isolationsebenen und Invarianten-Referenzen hinzugefügt.
  - Verbindliche Matrix der 10 Governance- und Laufzeit-Invarianten (INV-LOCAL-01 bis INV-SLA-10) in beiden READMEs verankert.
  - Umfassendes Drittanbieter-Lizenzinventar `THIRD_PARTY_LICENSES.md` mit vollständigem Abhängigkeits-Audit und Unprivilegiertheits-Nachweisen erstellt.
  - Zentrales Pfad B Marketing-Dossier `MARKETING-LOG.txt` mit 4 Zielgruppen-Personas, zweisprachigen Suchphrasen, 4-Wege-Vergleichsmatrix und Audit-Historie aufgesetzt.
  - `pyproject.toml` um standardisierte PEP 621 URLs (`Documentation`, `Changelog`, `Security`, `Third-Party Licenses`, `Marketing Log`, `LLM Context`, `Parent Organization`, `Umbrella Ecosystem`) erweitert.
  - `SECURITY.md` um verbindliche 48h-Erstreaktionszeit, 5-Tage-Triage-SLA und RunAsInvoker-Unprivilegiertheits-Zusicherung ergänzt.
  - CI-Workflow `.github/workflows/source-platform-smoke.yml` um `concurrency`-Absicherung und Bytecode-Kompilierung (`compileall`) gehärtet.
  - `llms.txt` auf Stand 2026-09-11 mit aktuellen Testdaten (46 Pytest, 35 Web Companion) aktualisiert.
  - Vertragstestsuite `tests/test_metadata.py` um umfassende Validierungen aller neuen Pfad B Artefakte und Invarianten erweitert.

- **PWA-Gerätesmoke-Testplan und sichere Testbibliothek bereitgestellt (2026-09-09, SNW-DOKUREADER-02)**:
  - `web_companion/PWA_TESTPLAN.md` fixiert die verbindliche Testmatrix für Android (Chrome) und iOS (Safari), definierte Viewports (412×915 px und 393×852 px mit Safe-Area-Insets), Offline-Kriterien sowie die Screenshot-Ablagestruktur für das Folgegate `TW-DOKUREADER-02`.
  - `web_companion/sample_library.json` stellt eine standardisierte, datenschutzsichere synthetische Referenzbibliothek (3 Themen, 7 Dokumente, 1 fehlend) im `dokureader-library-v1`-Format bereit.
  - Node-Testsuite in `web_companion/tests/pwa_mobile_smoke.test.mjs` um automatisierte Schema- und Testplan-Prüfungen erweitert (35/35 Node-Tests bestanden).

- **Web/PWA-Companion Accessibility Polish (TW-DOKUREADER-04):** Der
  Importbereich ist als Tastatur-Schaltfläche mit Drag-and-drop-Hinweis
  umgesetzt, Themenfilter sind native Schaltflächen mit aktuellem Zustand und
  Lade-/Fehlermeldungen verwenden eine höfliche Statusregion. Die bestehende
  lokale Export- und Offline-Grenze bleibt unverändert.

### Behoben / Fixed
- **Service-Worker-Cache-Isolation gehärtet (2026-08-31)**:
  - Der Aktivierungs-Handler löscht nur noch veraltete Cache-Versionen im
    Namensraum `dokureader-companion-`; Cache-Einträge anderer Anwendungen auf
    derselben Origin bleiben erhalten.
  - Ein verhaltensbasierter Node-Regressionstest belegt die Namespace-Grenze;
    der Web-Companion-Stand umfasst jetzt 33/33 grüne Tests.
- **macOS-/Linux-Runner-Beleg geschlossen (2026-08-26)**:
  - GitHub Actions Run `32918307130` für Commit `dc226c0` ist auf
    `macos-latest` und `ubuntu-latest` vollständig grün.
  - Der Portierungsplan trennt diesen Source-/Smoke-Beleg weiterhin klar von
    nicht geplanten signierten macOS-/Linux-Paketlinien.
- **Metadata-first UI-Polish abgeschlossen (2026-08-26)**:
  - Rechte Vorschau-/Exportspalte so verdichtet, dass Sammel-PDF und
    Bibliothek-JSON bei der belegten 1400×840-Ansicht vollständig sichtbar sind.
  - Themenaktionen umbrechen kontrolliert in zwei Zeilen; keine abgeschnittene
    Löschen-Aktion mehr. Sammel-PDF-Status steht in einer eigenen Zeile und
    Einzeldokumentzustände verwenden die korrekte Singularform.
  - Der Tk-Testaufbau begrenzt sporadische Initialisierungsfehler mit höchstens
    drei Versuchen. Zehn unabhängige Folgeläufe: 60/60 UI-Tests ohne Skip.
  - Synthetischer Win32-Visual-Smoke für Leer-, Drag-and-drop- und
    Textvorschauzustand ergänzt; kein Screenreader- oder Geräteclaim.
  - Finaler Gesamtreadback: 46/46 Python-Tests und 32/32 Web-Companion-Tests.
- **Versions- und Releaseflächen frisch synchronisiert (2026-08-26)**:
  - Runtime `1.0.1-dev`, Python `1.0.1.dev0` und Store-Paket `1.0.1.0` bleiben
    getrennte Rollen. GitHub hat weder Tags noch Releases; das lokale
    v1.0.0-EXE ist nur ein hashverifiziertes, nicht veröffentlichtes Artefakt.
  - Maschinenspezifischen absoluten Buildpfad aus beiden READMEs entfernt.
- **Testclaims zählen wieder getrennt statt summiert (2026-08-24)**:
  - Die Badges in `README.md` und `README_de.md` trugen `Tests: 70 passed`. Diese Zahl
    war eine Summe aus zwei verschiedenen Suiten (38 Pytest + 32 Node) und behauptete
    dabei etwas Falsches: Von den 38 Pytest-Tests waren 37 bestanden und einer
    übersprungen, es gab also nie 70 bestandene Tests. Die Aggregation verschluckte
    den Skip und machte die beiden Suiten ununterscheidbar — genau das, was ein
    Testbadge nicht tun darf.
  - Ersetzt durch zwei getrennte Badges: `Pytest: 45 tests, 0 failed` und
    `Web Companion: 32 passed`. Das Pytest-Badge nennt bewusst die gesammelte und
    die fehlgeschlagene Zahl statt der bestandenen: Letztere schwankt zwischen 44
    und 45, weil ein Test sporadisch überspringt (siehe nächster Abschnitt). Eine
    Zahl, die in einem Viertel der Läufe falsch ist, gehört nicht in ein Badge.
  - **Autoritativer Lauf** vom 2026-08-24 auf Commit `df41cf8`, Python 3.12.10
    (Windows), jede Suite einzeln und mit Exit-Code:
    - `python -X utf8 -m pytest -ra` → 45 gesammelt, 0 fehlgeschlagen, Exit 0
      (fünfzehn Läufe; 44–45 bestanden, siehe sporadischer Skip)
    - `node --test` in `web_companion/` → 32 bestanden, 0 fehlgeschlagen, Exit 0
    - `ruff check .` → All checks passed, Exit 0
    - `python tests/source_platform_smoke.py` → `source_platform_smoke: OK`, Exit 0
  - `RELEASE_STATUS.md` (38/37/1), `llms.txt` (`38+ tests, 100% clean` sowie
    `70 passed tests`) und `docs/con2_ANFORDERUNGSANALYSE.md` (`37 Pytest-Tests`,
    „Zwei erwartete Tkinter-Skips") auf denselben Lauf gebracht. Die Zahlen
    früherer Einträge bleiben unverändert und datiert.

### Geändert / Changed
- **Der „erwartete Tkinter-Skip" ist sporadisch, nicht umgebungsbedingt (2026-08-24)**:
  - Frühere Stände führten einen bis zwei Tkinter-Skips als erwartete Folge einer
    fehlenden Tcl/ttk-Runtime. Die Messung widerspricht dem: In fünfzehn Läufen derselben
    Sitzung trat der Skip viermal auf und elfmal nicht — bei unverändertem Host
    und unverändertem Testcode.
  - Die Bedingung sitzt in `tests/test_ui_accessibility.py` im `setUp` und greift,
    wenn `DokuReader.App()` einen `tk.TclError` wirft. Wäre Tcl auf diesem Host
    tatsächlich defekt, müsste **jeder** Test dieser Klasse überspringen — es war
    aber genau einer. Tkinter funktioniert hier; instabil ist der Aufbau.
  - Damit lösen sich die widersprüchlichen Altstände auf, die diese Aufgabe
    ausgelöst haben: 38/37/1 und 38/36/2 sind nicht zwei getrennte Readbacks mit
    eigener Historie, sondern derselbe instabile Test mit unterschiedlicher
    Trefferzahl. Eine schwankende Testzahl ist ein Befund über die Testinfrastruktur,
    kein Dokumentationsfehler.
  - `tests/test_metadata.py` prüft Badges und `llms.txt` jetzt auf **Struktur** statt
    auf feste Zahlen und Daten: dass es getrennte Suiten-Badges gibt und kein
    summierendes `Tests-…`-Badge zurückkehrt, und dass `llms.txt` einen
    wohlgeformten `Last-checked`-Kopf trägt. Die alte Fassung nagelte `70 passed`
    und `2026-08-20` fest und hätte bei jedem Testzuwachs erneut gebrochen —
    sie zementierte genau den Zustand, den diese Aufgabe beheben sollte.
  - Offen und bewusst nicht angefasst: die Ursache der Tk-Instabilität. Ein Eingriff
    in fremdes Test-Setup gehört nicht in eine Claim-Synchronisation; der Befund ist
    hier dokumentiert, damit die nächste schwankende Zahl nicht wieder als
    „zwei Readbacks" gelesen wird.
  - MSIX, WACK, Signierung und Store-Gates bleiben extern und werden durch keinen
    dieser Läufe belegt.

### Hinzugefügt / Added
- **Discoverability, README-Design, Badges, Security & Metadata Parity (Pfad B Audit 2026-08-20)**:
  - Shields.io Badges in `README.md` und `README_de.md` um GUI (`Python / Tkinter`), Plattform-Matrix (`Windows | macOS | Linux`), 70 verifizierte Tests (38 Pytest + 32 Node.js Companion Tests), Privacy (`100% Offline / Zero-Egress`) und Security (`Local-First`) synchronisiert.
  - Interaktives Mermaid-Sequenzdiagramm für die lokale Datenfluss- und Datenschutz-Isolationssequenz (Nutzer -> Desktop UI -> Lokaler Status `~/.dokubibliothek_state.json` -> Vorschau / Exporter -> Sammel-PDF & JSON-Export; 0 Netzwerk-Egress) in beiden Sprachfassungen integriert.
  - Zweisprachige `SECURITY.md` um 100% Offline- & Zero-Egress-Garantien, Originaldateischutz (In-Place Reference Only), Status- und Datenisolation, Non-Elevation (User-Mode-Betrieb) sowie direkte Sicherheitskontaktadresse (`security@ellmos.ai`) erweitert.
  - Ausführliche Geschwisterwerkzeuge-Matrix der `doc-bricks`-, `file-bricks`-, `dev-bricks`- und `open-bricks`-Ökosysteme (`LitZentrum`, `CleanMarkdown`, `UniversalDocsGrabber`, `UniversalInvoiceMail`, `UniversalMailCleaner`, `MailProcessor`, `PDFtoPDFocr`, `MediaBrain`, `DokuZen`, `ProFiler`, `ExplorerPro`, `DevCenter`, `CodeBox`, `open-bricks`) zweisprachig ergänzt.
  - Automatisierte Metadaten- und Dokumentations-Paritätstestsuite `tests/test_metadata.py` angelegt (validiert `pyproject.toml`, Shields-Badges, `llms.txt`, `SECURITY.md`, `store_package.json` und `CHANGELOG.md`).
  - `llms.txt` Last-checked-Zeitstempel auf 2026-08-20 und Testverifikationsstand (70 Tests: 38 Pytest + 32 Node.js 100% grün) nachgeführt.
- **Technische Hygiene & Code-Bereinigung (2026-08-14)**:
  - Unbenutzte Imports (`sys` in `DokuReader.py` und `_WARTUNG/check_store_readiness.py`) sowie ungenutzte Variablen (`errors` in `tests/test_bug_regressions.py`) vollständig bereinigt (`ruff check` 100% sauber).
  - PEP 8 E402 Import-Guards (`# noqa: E402`) in Wartungs- und Testskripten (`_WARTUNG/generate_store_media.py`, `tests/source_platform_smoke.py`, `tests/test_bug_regressions.py`, `tests/test_ui_accessibility.py`) standardisiert.
  - `pyproject.toml` um `pythonpath = ["."]` unter `[tool.pytest.ini_options]` erweitert für zuverlässige Standalone-Pytest-Ausführung.
  - Exception-Capture in Threading-Regressionstest `test_thread_safe_save` verankert (`self.assertEqual(errors, [])`).
  - `llms.txt` Last-checked Zeitstempel auf 2026-08-14 und Teststand (36 passed / 2 skipped, ruff 100% sauber, 32 Web Companion Node-Tests) synchronisiert.
- **Versions- und Release-Readback (2026-08-11)**:
  - Laufzeit `1.0.1-dev`, PEP-440-Metadaten `1.0.1.dev0` und Store-Paket `1.0.1.0` sind als getrennte Rollen dokumentiert.
  - README-Badges verweisen auf `1.0.1-dev`; ein öffentliches Release, MSIX, WACK- oder Store-Einreichung wird nicht behauptet.
  - `RELEASE_STATUS.md` und `PORTIERUNGSPLAN.md` halten die offenen externen Gates und die OneDrive-Read-only-Grenze fest.
- **Metadata-first A11y/UI-Polish (2026-08-11)**:
  - Semantische Namen, Rollen, Beschreibungen, Fokuspfade und der schreibgeschützte Vorschautext sind über einen testbaren Tkinter-Vertrag registriert.
  - Dokumentenliste, Vorschau, Leer-/Filter-/Drag-and-drop-Zustände und Return/Shift+F10-Tastaturpfade werden sichtbar und erklärend dargestellt.
  - Der Vertrag ist kein Screenreader-Abnahmetest; vollständige Tk-/visuelle Runner- und Gerätesmokes bleiben offene Gates.
>>>>>>> origin/master
- **Sichtbarkeit & Discoverability (Pfad B Audit 2026-07-30)**:
  - Dachorganisations-Badge für `open-bricks` und Pytest Test-Pass-Badge in `README.md` & `README_de.md` hinzugefügt.
  - `llms.txt` Index-Header auf `Last-checked: 2026-08-11` und Verifikationsstand (38 Pytest-Tests gesammelt, 36 bestanden/2 Tkinter-Skips + 32 Web Companion Node-Tests 100% grün) nachgeführt.
- **Sichtbarkeit & Discoverability (Pfad B Audit 2026-07-27)**:
  - Shields.io Badges für Python 3.10+, AGPL-3.0, den Entwicklungsstand `1.0.1-dev`, Platform Windows, LLM-Ready `llms.txt` und Ecosystem `doc-bricks` in `README.md` & `README_de.md` ergänzt; der frühere Versions-Badge ist damit abgelöst.
  - Standardisierter GitHub-Flavored-Markdown (`> [!NOTE]`) Callout-Block für KI/LLM-Assistenten und Ökosystem-Kontext (LitZentrum, CleanMarkdown, UniversalDocsGrabber) eingebunden.
  - Systemarchitektur-Diagramm (Mermaid) für Desktop Client, Export Engine (Combined PDF / JSON) und PWA Companion App (`web_companion`) hinzugefügt.
  - `llms.txt` Index-Header auf `Last-checked: 2026-07-27` und Verifikationsnotizen (34 Pytest-Tests + 32 Web Companion Node-Tests) aktualisiert.
- `pyproject.toml`: PEP 621-konformes Projekt-Metadaten- und Build-System inklusive Pytest-Konfiguration angelegt
- Erster Design-Refresh-Slice für die Desktop-Oberfläche: `DokuReader.py`
  rendert jetzt einen klareren Kopfbereich mit Untertitel, ein ruhigeres
  Farbsystem, konsistentere Karten-/Toolbar-Stile sowie aufgeräumtere
  Such-, Themen-, Dokument- und Exportflächen, ohne das bestehende
  Bedienmodell zu ändern.
- Windows-Store-Readiness-Gate `_WARTUNG/check_store_readiness.py` ergänzt. Es prüft
  Store-Metadaten, öffentliche Privacy-/Support-URLs, Pflichtdokumente, Store-Assets,
  Screenshots, EXE, MSIX, WACK-Runner und geparste WACK-JSON-Zusammenfassungen und
  kann erwartete externe Store-Blocker per `--allow-blockers` transparent ausgeben.
- WACK-Runner `_WARTUNG/run_windows_wack.py` ergänzt. Er bietet Dry-Run-Pfade,
  kontrollierte `appcert.exe`-Ausführung, Admin-/Tool-Blocker und `--parse-report`
  für XML-zu-JSON-Zusammenfassungen.
- Desktop-Dokumentliste hat jetzt einen sichtbaren Einstieg `Aktionen…` für
  `Als gelesen markieren`, `Gelesen-Markierung entfernen` und `Aus Bibliothek entfernen`.
  Derselbe Menüpfad ist zusätzlich per `Shift+F10` und Kontextmenü-Taste
  tastaturfreundlich erreichbar.

### Behoben / Fixed
- Der Bereich `Sammel-PDF` spiegelt seine Verfügbarkeit jetzt direkt im UI:
  Ohne aktuelles Thema oder ohne passende Dokumente bleibt die Exportaktion
  deaktiviert und erklärt den Zustand mit einer kurzen Statuszeile, statt erst
  nach dem Klick einen Hinweisdialog zu zeigen.
- Regressionstest für den macOS-/Linux-Dateiöffner prüft jetzt die kanonische
  `DokuReader.py` statt einer privaten Workstation-Kopie, damit die öffentliche
  Testsuite ohne lokale Zusatzdateien lauffähig bleibt.
- **BUG-D4**: `_split_dnd_paths` — `{` in Dateinamen (z.B. `bericht{2026}.txt`) wurde fälschlicherweise als
  DnD-Klammer-Öffner gewertet; alles davor Akkumulierte ging verloren. Fix: `{` wird nur als DnD-Trennzeichen
  gewertet, wenn der aktuelle Token noch leer ist.
- **BUG-D5**: `_split_dnd_paths` — `}` ohne vorherige öffnende Klammer spaltete den Token in zwei Teile.
  Fix: `}` schließt nur dann eine Klammer, wenn `in_brace=True`.
- **BUG-W1** (web_companion): `sw.js` `fetch`-Handler hatte keinen `.catch()`-Fallback — bei Netzwerkfehler
  warf der Service Worker unbehandelt, statt eine 503-Antwort zu liefern. Fix: `.catch()` gibt
  `new Response("Offline", { status: 503 })` zurück; CACHE-Version auf `v5` gebumpt.
- `manage_translations.py`: Fehler beim Lesen von `translations.json` (korrupte Datei / OS-Fehler) wurde nicht
  abgefangen — `json.JSONDecodeError` und `OSError` werden jetzt behandelt; Fallback auf leeres Dict.

### Geändert / Changed (Härtung / Hardening)
- `llms.txt`: Last-checked Datum auf 2026-07-25 aktualisiert
- `State.save()`: JSON-Serialisierung (`json.dumps`) läuft jetzt vollständig innerhalb des `_lock`,
  so dass kein anderer Thread `self.topics` mutieren kann, während der State geschrieben wird.
- `State.rename_topic(old, new)` und `State.remove_topic(topic)` als neue atomare, Lock-geschützte
  Methoden hinzugefügt. `App.rename_topic()` und `App.delete_topic()` nutzen diese Methoden
  statt direkter `dict`-Mutation auf `state_model.topics`.

### Hinzugefügt / Added (web_companion)
- **Lesestatus-Toggle + Export** (PORTIERUNGSPLAN Schritt 2):
  - `library.js`: `setRead(library, path, value)` schaltet den Gelesen-Status eines Dokuments anhand
    seines Pfads um (Pfad als stabiler Join-Key zum Desktop-Export).
  - `library.js`: `serializeLibrary(library)` serialisiert eine geparste Library zurück ins
    `dokureader-library-v1` JSON-Format (Feldnamen-Rückmapping: `sizeBytes→size_bytes` etc.).
    Das Desktop-Format wird ohne neue Schema-Version wiederverwendet — der Desktop kann es direkt
    reimportieren.
  - `app.js`: Dok-Karten sind jetzt klickbar und per Tastatur (Enter/Space) bedienbar; Klick
    schaltet Gelesen/Ungelesen um und re-rendert die Karte sofort.
  - `app.js`: Schaltfläche „Status exportieren" erscheint nach dem Laden einer Bibliothek;
    löst einen Browser-Download von `dokureader-library-v1.json` mit aktuellem Lesestatus aus.
  - `app.js`: `innerHTML` in `renderDocs`/`renderTopics` durch `replaceChildren()` und
    `textContent`-basierte DOM-Methoden ersetzt (kein XSS-Risiko durch statische Strings mehr).
  - `style.css`: `cursor: pointer` und `:hover/:focus-visible`-Border-Hervorhebung für Dok-Karten.
  - `index.html`: Schaltfläche `#export-btn` (initial `hidden`, wird nach Bibliotheksladung
    eingeblendet).

### Tests
- 16 neue Regressions- und Härtungstests für Desktop (Gesamt: 24 Python-Tests grün).
  - `TestD4SplitDndOeffnendeKlammer`: 3 Tests für BUG-D4
  - `TestD5SplitDndSchliessendekKlammer`: 2 Tests für BUG-D5
  - `TestThreadSafetyHaertung`: 6 Vertragstests für `rename_topic`, `remove_topic`, `save()`
- GUI-Regression erweitert: `tests/test_ui_accessibility.py` prüft jetzt zusätzlich den
  sichtbaren `Aktionen…`-Button und den Tastaturzugang zum Dokument-Kontextmenü.
- `tests/test_ui_accessibility.py` deckt jetzt auch den direkt erklärten
  Verfügbarkeitszustand des Sammel-PDF-Exports für leere, passende und
  filterleere Themen ab.
- 1 neuer Regressionstest (web_companion): `BUG-W1 regression: sw.js fetch hat .catch() für Offline-Fallback`.
- 7 neue Tests (web_companion) für `setRead` und `serializeLibrary` (Round-Trip-Verifikation):
  `setRead` toggle/false-return, `serializeLibrary` Feldmapping, Round-Trip, Status-Erhalt.
  (Gesamt web_companion: 32 Node-Tests grün).

### Dokumentation / Documentation
- README und README_de um Workflow-Fit und Abgrenzung innerhalb der doc-bricks-Familie ergänzt; `llms.txt` auf den Sichtbarkeitscheck vom 2026-07-25 mit aktuellen Suchphrasen und External-Discovery-Notes synchronisiert.

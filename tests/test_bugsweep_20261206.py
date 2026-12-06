"""Regressionstests — Bugsweep DokuReader 2026-12-06 (Themen-Pfadalias- & Duplikat-Integrität)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

import DokuReader as app


def test_canonical_topic_path_matching_handles_windows_drive_aliases_cross_platform(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Windows-Laufwerkspfade mit '/' vs. '\\', '..' und Groß-/Kleinschreibung müssen
    plattformübergreifend (auch unter Linux/macOS-CI) als derselbe Themenpfad erkannt werden,
    während relative und laufwerksrelative Pfade strikt getrennt bleiben."""
    import posixpath

    assert app._paths_match_in_topic(
        "C:/Users/test/Docs/Bericht.pdf",
        r"c:\users\test\docs\sub\..\Bericht.pdf",
    ) is True
    assert app._paths_match_in_topic(
        r"\\Server\Share\Akten\Fall_1.pdf",
        "//server/share/akten/Fall_1.pdf",
    ) is True
    assert app._paths_match_in_topic("Bericht.pdf", r"C:\Users\test\Docs\Bericht.pdf") is False
    assert app._paths_match_in_topic("/Bericht.pdf", r"C:\Bericht.pdf") is False

    # Simuliere POSIX-Umgebung (Linux/macOS): Windows-Laufwerkspfade und UNC-Pfade aus
    # Companion-Exporten müssen auch unter posixpath kanonisch abgeglichen werden, ohne
    # os.path über das Ende der Testfunktion hinaus für Pytest-Hooks umzubiegen.
    with monkeypatch.context() as mp:
        mp.setattr(app.os, "name", "posix")
        mp.setattr(app.os, "path", posixpath)
        assert app._paths_match_in_topic(
            "C:/Users/test/Docs/Bericht.pdf",
            r"c:\users\test\docs\sub\..\Bericht.pdf",
        ) is True
        assert app._paths_match_in_topic(
            r"\\Server\Share\Akten\Fall_1.pdf",
            "//server/share/akten/Fall_1.pdf",
        ) is True
        assert app._paths_match_in_topic(
            r"\\Server\Share\..\..\Fall_1.pdf",
            "//server/share/Fall_1.pdf",
        ) is True
        assert app._paths_match_in_topic("///var/docs/Fall_1.pdf", "/var/docs/Fall_1.pdf") is True
        assert app._paths_match_in_topic("//server/share/Fall_1.pdf", "/server/share/Fall_1.pdf") is False
        assert app._paths_match_in_topic("Bericht.pdf", "/home/user/Docs/Bericht.pdf") is False
        assert app._paths_match_in_topic(
            "/home/user/Docs/sub/../Bericht.pdf",
            "/home/user/Docs/Bericht.pdf",
        ) is True


def test_state_load_deduplicates_identical_and_alias_paths_per_topic_preserving_read_true(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Doppelte oder Slash-Alias-Einträge im selben Thema in .dokubibliothek_state.json
    dürfen weder mehrfach geladen werden noch ein gesetztes read=True verlieren."""
    state_path = tmp_path / "state.json"
    payload = {
        "topics": {
            "Forschung": [
                {"path": "C:/Docs/Studie.pdf", "read": False, "note": "first"},
                {"path": r"C:\Docs\Studie.pdf", "read": True},
                {"path": "C:/Docs/Studie.pdf", "read": False},
                {"path": "relativ.txt", "read": False},
                {"path": "relativ.txt", "read": True},
            ],
            "Zweitthema": [
                {"path": "C:/Docs/Studie.pdf", "read": False},
            ],
        },
        "current_topic": "Forschung",
    }
    state_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(app, "STATE_FILE", str(state_path))

    state = app.State()
    state.load()

    assert state.load_failed is False
    forschung_docs = state.list_docs("Forschung")
    assert len(forschung_docs) == 2
    assert forschung_docs[0]["path"] == "C:/Docs/Studie.pdf"
    assert forschung_docs[0]["read"] is True
    assert forschung_docs[0]["note"] == "first"
    assert forschung_docs[1] == {"path": "relativ.txt", "read": True}
    # Gleiche Datei in einem anderen Thema bleibt unabhängig ungelesen
    assert state.list_docs("Zweitthema") == [{"path": "C:/Docs/Studie.pdf", "read": False}]


def test_gui_reload_docs_survives_duplicate_topic_entries_without_tclerror(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Selbst bei direkten In-Memory-Duplikaten darf _reload_docs() nicht mit
    tkinter.TclError ('Item ... already exists') abstürzen."""
    if not (
        sys.platform.startswith("win")
        or os.environ.get("DISPLAY")
        or os.environ.get("WAYLAND_DISPLAY")
    ):
        pytest.skip("Tk UI requires a display")

    doc = tmp_path / "Doppelt.pdf"
    doc.write_bytes(b"%PDF-1.4\n%%EOF\n")
    state_path = tmp_path / "state.json"
    state_path.write_text(
        json.dumps(
            {
                "topics": {
                    "Thema": [
                        {"path": str(doc), "read": False},
                        {"path": str(doc), "read": True},
                    ]
                },
                "current_topic": "Thema",
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(app, "STATE_FILE", str(state_path))
    monkeypatch.setattr(app.messagebox, "showwarning", Mock())

    ui = None
    for _ in range(3):
        try:
            ui = app.App()
            break
        except (app.tk.TclError, RuntimeError) as exc:
            partial = getattr(app.tk, "_default_root", None)
            if partial is not None:
                try:
                    partial.destroy()
                except app.tk.TclError:
                    pass
            if "already exists" in str(exc).lower():
                raise
    if ui is None:
        pytest.skip("Tkinter unavailable")

    try:
        ui.withdraw()
        # Auch direkte In-Memory-Duplikate dürfen doc_tree.insert nicht sprengen
        ui.state_model.topics["Thema"] = [
            {"path": str(doc), "read": False},
            {"path": str(doc), "read": True},
            {"path": str(doc).replace("\\", "/"), "read": False},
        ]
        ui._reload_docs()
        items = ui.doc_tree.get_children()
        assert len(items) == 1
        assert "read" in ui.doc_tree.item(items[0], "tags")
    finally:
        ui.destroy()


def test_add_docs_set_read_and_remove_doc_deduplicate_slash_and_backslash_aliases(
    tmp_path: Path,
) -> None:
    """Dateidialog ('/') und Explorer-Drag-and-drop ('\\') für dieselbe Datei im selben Thema
    dürfen keinen Doppeleintrag anlegen; ein anderes Thema bleibt weiterhin separat."""
    pdf = tmp_path / "Kapitel_1.pdf"
    pdf.write_bytes(b"%PDF-1.4\n%%EOF\n")
    slash_path = str(pdf).replace("\\", "/")
    backslash_path = str(pdf).replace("/", "\\") if os.name == "nt" else str(pdf)
    dotdot_alias = str(tmp_path / "unterordner" / ".." / "Kapitel_1.pdf")

    state = app.State()
    assert state.add_docs("Studium", [slash_path, dotdot_alias]) == 1
    assert state.add_docs("Studium", [backslash_path]) == 0
    assert len(state.list_docs("Studium")) == 1

    # In einem zweiten Thema darf dieselbe Datei unabhängig referenziert werden
    assert state.add_docs("Archiv", [backslash_path]) == 1
    assert len(state.list_docs("Archiv")) == 1

    # set_read und remove_doc funktionieren auch über Pfad-Aliasse konsistent je Thema
    state.set_read("Studium", dotdot_alias, True)
    assert state.list_docs("Studium")[0]["read"] is True
    assert state.list_docs("Archiv")[0]["read"] is False

    # collection_snapshot dedupliziert zu mergende Themen-Dokumente, behält aber alle geschützten Rohpfade
    state.topics["Archiv"] = [
        {"path": slash_path, "read": False},
        {"path": backslash_path, "read": True},
    ]
    snap_docs, snap_protected = state.collection_snapshot("Archiv")
    assert len(snap_docs) == 1
    assert snap_docs[0]["read"] is True
    assert len(snap_protected) == 3

    state.remove_doc("Studium", dotdot_alias)
    assert state.list_docs("Studium") == []
    assert len(state.list_docs("Archiv")) == 2


def test_reconcile_coalesces_duplicate_alias_records_without_clobbering_toggled_status() -> None:
    """Enthält ein älterer Companion-Export im selben Thema zwei Alias-Einträge derselben Datei,
    bei denen im Companion nur eine Karte umgeschaltet wurde, darf der zweite Eintrag die
    Statusänderung beim Reimport weder überschreiben noch die Zähler doppelt erhöhen."""
    # Fall 1: Lokal ungelesen (False) -> Companion hat erste Alias-Karte auf True geschaltet,
    # zweite Alias-Karte blieb False.
    state = app.State()
    state.topics = {"Forschung": [{"path": r"C:\Docs\Paper.pdf", "read": False}]}
    incoming_mark_read = {
        "schema_version": app.LIBRARY_EXPORT_SCHEMA,
        "topics": [
            {
                "name": "Forschung",
                "documents": [
                    {"path": "C:/Docs/Paper.pdf", "read": True},
                    {"path": r"C:\Docs\Paper.pdf", "read": False},
                ],
            },
            {
                "name": "Fremd",
                "documents": [
                    {"path": "C:/Fremd/Geheim.pdf", "read": True},
                    {"path": r"C:\Fremd\Geheim.pdf", "read": False},
                ],
            },
        ],
    }
    summary_1 = state.reconcile_from_export(incoming_mark_read)
    assert state.list_docs("Forschung")[0]["read"] is True
    assert summary_1 == {"matched": 1, "updated": 1, "unchanged": 0, "unmatched": 1}

    # Fall 2: Lokal gelesen (True) -> Companion hat erste Alias-Karte auf False zurückgeschaltet,
    # zweite Alias-Karte blieb True.
    incoming_mark_unread = {
        "schema_version": app.LIBRARY_EXPORT_SCHEMA,
        "topics": [
            {
                "name": "Forschung",
                "documents": [
                    {"path": "C:/Docs/Paper.pdf", "read": False},
                    {"path": r"C:\Docs\Paper.pdf", "read": True},
                ],
            }
        ],
    }
    summary_2 = state.reconcile_from_export(incoming_mark_unread)
    assert state.list_docs("Forschung")[0]["read"] is False
    assert summary_2 == {"matched": 1, "updated": 1, "unchanged": 0, "unmatched": 0}

    # Fall 3: Unveränderte doppelte Alias-Einträge zählen genau einmal als unchanged=1 (keine Doppelzählung).
    incoming_unchanged = {
        "schema_version": app.LIBRARY_EXPORT_SCHEMA,
        "topics": [
            {
                "name": "Forschung",
                "documents": [
                    {"path": "C:/Docs/Paper.pdf", "read": False},
                    {"path": r"C:\Docs\Paper.pdf", "read": False},
                ],
            }
        ],
    }
    summary_3 = state.reconcile_from_export(incoming_unchanged)
    assert state.list_docs("Forschung")[0]["read"] is False
    assert summary_3 == {"matched": 1, "updated": 0, "unchanged": 1, "unmatched": 0}

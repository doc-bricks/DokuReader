#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dokumentenbibliothek mit Themen, Vorschau, Gelesen/ungelesen, Doppelklick-Öffnen
und Sammel-PDF-Export (alle/gelesene/ungelesene) mit vielen Fallbacks.

Features:
- GUI mit Tkinter
- Themen anlegen/umbenennen/löschen
- Dateien pro Thema verwalten (nur Verweise, Originaldateien bleiben unberührt)
- Drag & Drop hinzufügen (optional: tkinterdnd2)
- Rechtsklick: als gelesen markieren (grün + ✓), Markierung entfernen, aus Bibliothek entfernen
- Doppelklick: Datei im Standardprogramm des OS öffnen (Windows/macOS/Linux)
- Vorschau:
  * Bilder (Pillow)
  * Textdateien (UTF-8 -> Latin-1 -> Hexdump-Fallback)
  * PDF (pdf2image oder PyMuPDF; sonst Metadaten)
  * DOCX (python-docx), ODT (odfpy); sonst Metadaten
- Export Sammel-PDF auf Desktop: Thema_alle.pdf / Thema_gelesene.pdf / Thema_ungelesene.pdf
  * PDFs direkt
  * TXT/Bilder -> PDF (ReportLab und/oder Pillow)
  * DOC/DOCX/ODT/RTF -> PDF via LibreOffice (headless) oder Word COM (Windows, pywin32)
  * Merge via pypdf oder PyPDF2
- Persistenz: JSON im Home-Verzeichnis (.dokubibliothek_state.json)
"""

import sys

# The windowed executable also serves as its bounded Word conversion helper.
if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--word-conversion-helper":
    try:
        from office_conversion import word_helper_main
        helper_status = word_helper_main(sys.argv[2:])
    except Exception:
        # A windowed helper must not display an unhandled-error dialog.
        helper_status = 1
    raise SystemExit(helper_status)

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--libreoffice-process-helper":
    try:
        from libreoffice_process import helper_main
        helper_status = helper_main(sys.argv[2:])
    except Exception:
        helper_status = 1
    raise SystemExit(helper_status)

import os
import re
import ntpath
import posixpath
import json
import shutil
import subprocess
import tempfile
import platform
import threading
import queue
import hashlib
from datetime import datetime, timezone
from pathlib import Path
from office_conversion import convert_word_to_pdf, valid_pdf
from libreoffice_process import run_libreoffice_process

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog

# Optionale Bibliotheken
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except Exception:
    PIL_AVAILABLE = False

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas as rl_canvas
    from reportlab.lib.units import cm
    from reportlab.lib.utils import ImageReader
    REPORTLAB_AVAILABLE = True
except Exception:
    REPORTLAB_AVAILABLE = False

try:
    from pypdf import PdfReader as _PdfReader
    from pypdf import PdfWriter as _PdfWriter
except Exception:
    try:
        from PyPDF2 import PdfReader as _PdfReader
        from PyPDF2 import PdfWriter as _PdfWriter
    except Exception:
        _PdfReader = None
        _PdfWriter = None

# PDF-Vorschau optional
try:
    from pdf2image import convert_from_path
    PDF2IMG_AVAILABLE = True
except Exception:
    PDF2IMG_AVAILABLE = False

try:
    import fitz  # PyMuPDF
    PYMUPDF_AVAILABLE = True
except Exception:
    PYMUPDF_AVAILABLE = False

# Office-Textauszug optional
try:
    import docx
    DOCPREVIEW_AVAILABLE = True
except Exception:
    DOCPREVIEW_AVAILABLE = False

try:
    from odf import text as odf_text, teletype
    from odf.opendocument import load as odf_load
    ODFPREVIEW_AVAILABLE = True
except Exception:
    ODFPREVIEW_AVAILABLE = False

# Drag&Drop optional
try:
    import tkinterdnd2 as tkdnd
    TKDND_AVAILABLE = True
except Exception:
    TKDND_AVAILABLE = False


def read_text_with_fallback(path, max_chars=None):
    """Liest eine Textdatei: BOM (UTF-16/UTF-8) -> UTF-8 -> Windows-1252 -> Latin-1 -> Hexdump.

    Windows-Textdateien sind oft ANSI (cp1252: €, „“, –) oder UTF-16 („Unicode“ im
    alten Editor); mit nur UTF-8/Latin-1 wurden sie in Vorschau und Sammel-PDF zu Zeichensalat.
    """
    try:
        with open(path, "rb") as f:
            head = f.read(2)
    except OSError:
        return None
    encodings = ["utf-16"] if head in (b"\xff\xfe", b"\xfe\xff") else ["utf-8-sig", "cp1252", "latin-1"]
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read(max_chars) if max_chars is not None else f.read()
        except (OSError, UnicodeDecodeError):
            continue
    try:
        with open(path, "rb") as f:
            return f.read(256).hex(" ")
    except OSError:
        return None


APP_NAME = "Dokumentenbibliothek"
APP_VERSION = "1.0.1-dev"
STATE_FILE = str(Path.home() / ".dokubibliothek_state.json")
LIBRARY_EXPORT_SCHEMA = "dokureader-library-v1"
MAX_LIBRARY_IMPORT_BYTES = 16 * 1024 * 1024

SUPPORTED_EXTS = {
    ".txt", ".doc", ".docx", ".pdf", ".odt", ".rtf",
    ".jpg", ".jpeg", ".gif", ".png"
}
IMAGE_EXTS = {".jpg", ".jpeg", ".gif", ".png"}
WORD_EXTS = {".doc", ".docx", ".odt", ".rtf"}
TXT_EXTS = {".txt"}
PDF_EXTS = {".pdf"}

# Vorschau-Einstellungen
TXT_PREVIEW_CHARS = 5000
OFFICE_PREVIEW_PARAGRAPHS = 30

# Tkinter has no portable ``accessibleName`` option.  Keep the semantic
# contract next to each widget so native labels/states/focus order and future
# accessibility bridges have one authoritative source of metadata.
A11Y_CONTRACT_VERSION = "1.0"


def apply_accessibility_metadata(widget, *, name: str, description: str, role: str, focusable: bool) -> dict[str, object]:
    """Attach the metadata-first accessibility contract to a Tk widget.

    The metadata is intentionally plain Python data: Tk/ttk expose native
    text, state and keyboard focus to the platform, while this contract keeps
    the semantic name, description and role testable and bridgeable without
    pretending that a local Tk smoke is a screen-reader acceptance test.
    """
    metadata = {
        "name": name,
        "description": description,
        "role": role,
        "focusable": bool(focusable),
        "contract_version": A11Y_CONTRACT_VERSION,
    }
    setattr(widget, "_dokureader_accessibility", metadata)
    setattr(widget, "accessible_name", name)
    setattr(widget, "accessible_description", description)
    setattr(widget, "accessible_role", role)
    try:
        widget.configure(takefocus="1" if focusable else "0")
    except (AttributeError, tk.TclError):
        # Small test doubles and a few Tk platform widgets may not expose the
        # option; their semantic metadata remains useful and verifiable.
        pass
    return metadata


def human_size(num_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if num_bytes < 1024:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024
    return f"{num_bytes:.1f} TB"


def _known_desktop_folder() -> str | None:
    """Echter Windows-Desktop (FOLDERID_Desktop) — auch bei OneDrive-Ordnersicherung."""
    if platform.system() != "Windows":
        return None
    try:
        import ctypes
        import uuid
        from ctypes import wintypes

        class _Guid(ctypes.Structure):
            _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                        ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

        folder = uuid.UUID("{B4BFCC3A-DB2C-424C-B029-7FE99A87C641}")
        guid = _Guid(folder.fields[0], folder.fields[1], folder.fields[2],
                     (ctypes.c_ubyte * 8)(*folder.bytes[8:]))
        path = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(path)) != 0:
            return None
        try:
            return path.value
        finally:
            ctypes.windll.ole32.CoTaskMemFree(path)
    except (OSError, AttributeError, ValueError):
        return None


def desktop_path() -> Path:
    # Path.home()/"Desktop" ist mit OneDrive-Ordnersicherung (Windows-11-Standard) ein alter,
    # unsichtbarer Ordner; der sichtbare Desktop liegt dann unter …\OneDrive\Desktop.
    known = _known_desktop_folder()
    if known and Path(known).is_dir():
        return Path(known)
    p = Path.home() / "Desktop"
    return p if p.exists() else Path.home()


def collection_pdf_filename(topic: str, filter_mode: str) -> str:
    """Erstellt einen kurzen Dateinamen ohne Pfadanteile und erhält echte Umlaute."""
    if filter_mode not in {"alle", "gelesene", "ungelesene"}:
        raise ValueError("Unbekannter Lesestatus-Filter")
    invalid = '<>:"/\\|?*'
    clean = "".join(
        "_" if char in invalid or ord(char) < 32 or 0xD800 <= ord(char) <= 0xDFFF else char
        for char in topic
    ).strip(" .")
    clean = clean[:100].rstrip(" .") or "Thema"
    if clean != topic:
        digest = hashlib.sha256(topic.encode("utf-8", errors="surrogatepass")).hexdigest()[:12]
        clean += "_" + digest
    return f"{clean}_{filter_mode}.pdf"


def pdf_part_problem(path: str) -> str | None:
    """Grund, warum eine Quell-PDF nicht ins Sammel-PDF kann, sonst None.

    Eine einzige passwortgeschützte oder beschädigte PDF ließ sonst den ganzen
    Sammel-PDF-Export scheitern, ohne zu sagen, welche Datei betroffen war.
    """
    if _PdfReader is None:
        return None
    if not os.path.isfile(path):
        return "Datei fehlt"
    try:
        reader = _PdfReader(path)
        if reader.is_encrypted and not reader.decrypt(""):
            return "Passwortgeschützte PDF"
        if not len(reader.pages):
            return "PDF ohne Seiten"
    except Exception:
        # Die PDF-Backends haben eigene Fehlerklassen (u. a. für fehlende Passwörter).
        return "PDF nicht lesbar (beschädigt oder Passwortgeschützt)"
    return None


def is_original_document(path: str | os.PathLike[str], original_paths: list[str]) -> bool:
    """Erkennt auch Pfadaliasse zu einer referenzierten Originaldatei."""
    destination = os.path.normcase(os.path.realpath(path))
    for original in original_paths:
        try:
            if destination == os.path.normcase(os.path.realpath(original)):
                return True
            if os.path.samefile(path, original):
                return True
        except (OSError, ValueError):
            # Fehlende Dateien sind anhand ihres normalisierten Pfades geschützt.
            continue
    return False


def collection_output_path(directory: Path, filename: str, original_paths: list[str]) -> Path:
    """Wählt bei einer Kollision mit Originalen eine freie nummerierte Ausgabe."""
    output = directory / filename
    if not is_original_document(output, original_paths):
        return output
    index = 1
    while True:
        candidate = output.with_name(f"{output.stem} ({index}){output.suffix}")
        if not os.path.lexists(candidate) and not is_original_document(candidate, original_paths):
            return candidate
        index += 1


def isoformat_utc(timestamp: float) -> str:
    """Formatiert einen Unix-Timestamp als UTC-ISO-8601-Zeitstempel."""
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat().replace("+00:00", "Z")


def build_library_document_record(doc: dict) -> dict | None:
    """Leitet aus einem State-Dokument einen exportierbaren Metadatensatz ab."""
    path = doc.get("path")
    if not isinstance(path, str) or not path:
        return None

    record = {
        "path": path,
        "filename": os.path.basename(path),
        "extension": Path(path).suffix.lower(),
        "read": bool(doc.get("read", False)),
        "size_bytes": None,
        "mtime": None,
        "missing": True,
    }
    try:
        stat_result = os.stat(path)
    except OSError:
        return record

    record["size_bytes"] = stat_result.st_size
    record["mtime"] = isoformat_utc(stat_result.st_mtime)
    record["missing"] = False
    return record


def build_library_export_payload(topics: dict[str, list[dict]], current_topic: str | None = None) -> dict:
    """Erstellt das Austauschformat `dokureader-library-v1` aus dem aktuellen State."""
    export_topics: list[dict] = []
    document_total = 0
    missing_total = 0

    for topic_name in sorted(topics.keys(), key=str.lower):
        records: list[dict] = []
        docs = _dedupe_topic_docs(topics.get(topic_name, []))
        sorted_docs = sorted(
            docs,
            key=lambda d: (
                os.path.basename(str(d.get("path", ""))).lower(),
                str(d.get("path", "")).lower(),
            ),
        )
        for doc in sorted_docs:
            record = build_library_document_record(doc)
            if record is None:
                continue
            records.append(record)
            document_total += 1
            if record["missing"]:
                missing_total += 1
        export_topics.append(
            {
                "name": topic_name,
                "document_count": len(records),
                "documents": records,
            }
        )

    return {
        "schema_version": LIBRARY_EXPORT_SCHEMA,
        "exported_at": isoformat_utc(datetime.now(tz=timezone.utc).timestamp()),
        "app_name": APP_NAME,
        "app_version": APP_VERSION,
        "current_topic": current_topic,
        "topics": export_topics,
        "totals": {
            "topic_count": len(export_topics),
            "document_count": document_total,
            "missing_documents": missing_total,
        },
    }


def write_library_export(path: str | os.PathLike[str], payload: dict) -> None:
    """Ersetzt den UTF-8-JSON-Export erst nach vollständigem Schreiben atomar."""
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    serialized.encode("utf-8")
    destination = os.path.abspath(path)
    temporary_path = None
    descriptor = None
    try:
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=".dokureader-export-", suffix=".tmp",
            dir=os.path.dirname(destination),
        )
        stream = os.fdopen(descriptor, "w", encoding="utf-8")
        descriptor = None
        with stream as f:
            f.write(serialized)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary_path, destination)
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if temporary_path is not None:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass


_WIN_UNC_PATH_RE = re.compile(r"^(?:\\\\|//)[^/\\]+[\\/][^/\\]+(?:[\\/]|$)")


def _is_windows_explicit_path(path: str) -> bool:
    """Erkennt vollqualifizierte Windows-Laufwerks- oder UNC-Pfade plattformunabhängig."""
    if (
        len(path) >= 3
        and path[0].isascii()
        and path[0].isalpha()
        and path[1] == ":"
        and path[2] in ("/", "\\")
    ):
        return True
    return bool(_WIN_UNC_PATH_RE.match(path))


def _is_explicit_absolute_path(path: str) -> bool:
    """Erkennt echte vollqualifizierte Pfade plattformübergreifend ohne Laufwerks-CWD-Auflösung."""
    if _is_windows_explicit_path(path):
        return True
    if os.name == "nt":
        # Unter Windows ist '/foo.pdf' laufwerksrelativ zum CWD und kein vollqualifizierter Pfad.
        return False
    return os.path.isabs(path)


def _canonical_topic_doc_key(path: str) -> str:
    """Erzeugt einen kollisionsfreien, plattformkonsistenten Schlüssel für Dokumentpfade je Thema."""
    if _is_windows_explicit_path(path):
        return "win:" + ntpath.normpath(path).lower()
    if os.name != "nt" and path.startswith("/"):
        return "posix:" + posixpath.normpath(path)
    return "rel:" + path


def _dedupe_topic_docs(docs: list[dict]) -> list[dict]:
    """Dedupliziert Dokumenteinträge innerhalb eines Themas ohne Verlust gesetzter read-Flags."""
    deduped: list[dict] = []
    by_key: dict[str, dict] = {}
    for doc in docs:
        if not isinstance(doc, dict):
            continue
        path = doc.get("path")
        if not isinstance(path, str) or not path:
            continue
        key = _canonical_topic_doc_key(path)
        read_flag = bool(doc.get("read", False))
        existing = by_key.get(key)
        if existing is None:
            copied = {**doc, "read": read_flag}
            by_key[key] = copied
            deduped.append(copied)
        else:
            if read_flag:
                existing["read"] = True
            for extra_key, extra_val in doc.items():
                if extra_key not in existing:
                    existing[extra_key] = extra_val
    return deduped


def _paths_match_in_topic(existing_path: str, incoming_path: str) -> bool:
    """Vergleicht Dokumentpfade innerhalb desselben Themas exakt oder über kanonische Aliasse."""
    if existing_path == incoming_path:
        return True
    if _canonical_topic_doc_key(existing_path) == _canonical_topic_doc_key(incoming_path):
        return True
    existing_is_win = _is_windows_explicit_path(existing_path)
    incoming_is_win = _is_windows_explicit_path(incoming_path)
    if existing_is_win != incoming_is_win:
        return False
    if existing_is_win and os.name != "nt":
        return False
    if not (_is_explicit_absolute_path(existing_path) and _is_explicit_absolute_path(incoming_path)):
        return False
    if os.path.isabs(existing_path) and os.path.isabs(incoming_path):
        try:
            if os.path.normcase(os.path.realpath(existing_path)) == os.path.normcase(
                os.path.realpath(incoming_path)
            ):
                return True
            if os.path.samefile(existing_path, incoming_path):
                return True
        except (OSError, ValueError):
            pass
    return False


def validate_library_export_payload(payload: object) -> list[tuple[str, str, bool]]:
    """Prüft ein `dokureader-library-v1`-Objekt strikt vor jeder Statusübernahme."""
    if not isinstance(payload, dict):
        raise ValueError("Ungültiges Bibliotheksformat: JSON-Wurzel muss ein Objekt sein.")
    schema = payload.get("schema_version")
    if schema != LIBRARY_EXPORT_SCHEMA:
        raise ValueError(
            f"Unbekanntes Schema: {schema!r} (erwartet: {LIBRARY_EXPORT_SCHEMA})."
        )
    current_topic = payload.get("current_topic")
    if current_topic is not None and not isinstance(current_topic, str):
        raise ValueError("Ungültiges Feld 'current_topic': String oder null erwartet.")
    topics = payload.get("topics")
    if not isinstance(topics, list):
        raise ValueError("Ungültiges Feld 'topics': Liste erwartet.")

    records: list[tuple[str, str, bool]] = []
    for topic_entry in topics:
        if not isinstance(topic_entry, dict):
            raise ValueError("Ungültiger Themeneintrag im JSON-Import.")
        topic_name = topic_entry.get("name")
        docs = topic_entry.get("documents")
        if not isinstance(topic_name, str) or not topic_name or not isinstance(docs, list):
            raise ValueError("Jedes Thema benötigt 'name' (String) und 'documents' (Liste).")
        for doc_entry in docs:
            if not isinstance(doc_entry, dict):
                raise ValueError("Ungültiger Dokumenteintrag im JSON-Import.")
            doc_path = doc_entry.get("path")
            doc_read = doc_entry.get("read")
            if not isinstance(doc_path, str) or not doc_path or not isinstance(doc_read, bool):
                raise ValueError(
                    "Jedes Dokument im JSON-Import benötigt 'path' (String) und 'read' (Boolean)."
                )
            records.append((topic_name, doc_path, doc_read))
    return records


def read_library_export(path: str | os.PathLike[str]) -> dict:
    """Liest und validiert eine `dokureader-library-v1.json`-Datei mit Größenlimit."""
    with open(path, "rb") as handle:
        raw = handle.read(MAX_LIBRARY_IMPORT_BYTES + 1)
    if len(raw) > MAX_LIBRARY_IMPORT_BYTES:
        raise ValueError(
            f"JSON-Importdatei überschreitet das Größenlimit ({human_size(MAX_LIBRARY_IMPORT_BYTES)})."
        )
    try:
        decoded = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("JSON-Importdatei ist kein gültiges UTF-8.") from exc
    try:
        payload = json.loads(decoded)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Ungültiges JSON: {exc.msg} (Zeile {exc.lineno}).") from exc
    except RecursionError as exc:
        raise ValueError("JSON-Importdatei ist unzulässig tief verschachtelt.") from exc
    validate_library_export_payload(payload)
    return payload


def reconcile_library_export_payload(
    topics: dict[str, list[dict]], payload: dict
) -> dict[str, int]:
    """Gleicht den `read`-Status vorhandener Bibliothekseinträge gegen einen v1-Export ab."""
    records = validate_library_export_payload(payload)
    matched_groups: dict[tuple[str, tuple[int, ...]], list[bool]] = {}
    unmatched_keys: set[tuple[str, str]] = set()

    for topic_name, incoming_path, incoming_read in records:
        local_docs = topics.get(topic_name)
        if not local_docs:
            unmatched_keys.add((topic_name, _canonical_topic_doc_key(incoming_path)))
            continue
        target_indices = tuple(
            idx
            for idx, doc in enumerate(local_docs)
            if _paths_match_in_topic(str(doc.get("path", "")), incoming_path)
        )
        if not target_indices:
            unmatched_keys.add((topic_name, _canonical_topic_doc_key(incoming_path)))
            continue
        group_key = (topic_name, target_indices)
        matched_groups.setdefault(group_key, []).append(incoming_read)

    matched = 0
    updated = 0
    unchanged = 0
    for (topic_name, target_indices), incoming_reads in matched_groups.items():
        local_docs = topics[topic_name]
        before_reads = [bool(local_docs[idx].get("read", False)) for idx in target_indices]
        if len(set(incoming_reads)) == 1:
            effective_read = incoming_reads[0]
        elif all(before_reads):
            effective_read = False
        elif not any(before_reads):
            effective_read = True
        else:
            effective_read = incoming_reads[-1]

        changed_any = False
        for idx, was_read in zip(target_indices, before_reads):
            local_docs[idx]["read"] = effective_read
            if was_read != effective_read:
                changed_any = True
        matched += 1
        if changed_any:
            updated += 1
        else:
            unchanged += 1

    return {
        "matched": matched,
        "updated": updated,
        "unchanged": unchanged,
        "unmatched": len(unmatched_keys),
    }


class State:
    """
    Verwaltet den Anwendungszustand (Themen, Dokumente, Gelesen-Status).

    Attributes:
        topics: dict[str, list[dict]] - Themen mit zugeordneten Dokumenten
        current_topic: str | None - Aktuell ausgewähltes Thema
    """
    def __init__(self):
        self.topics: dict[str, list[dict]] = {}
        self.current_topic: str | None = None
        self._lock = threading.Lock()
        self.load_failed = False
        self.recovery_path: str | None = None

    def _preserve_unreadable_state(self):
        """Sichert die Originalbytes exklusiv; bei Fehler bleibt Speichern gesperrt."""
        backup_path = None
        descriptor = None
        complete = False
        try:
            source_path = os.path.abspath(STATE_FILE)
            with open(source_path, "rb") as source:
                descriptor, backup_path = tempfile.mkstemp(
                    prefix=os.path.basename(source_path) + ".damaged-", suffix=".bak",
                    dir=os.path.dirname(source_path),
                )
                stream = os.fdopen(descriptor, "wb")
                descriptor = None
                with stream as destination:
                    shutil.copyfileobj(source, destination)
                    destination.flush()
                    os.fsync(destination.fileno())
            self.recovery_path = backup_path
            complete = True
        except OSError:
            self.recovery_path = None
        finally:
            if descriptor is not None:
                os.close(descriptor)
            if backup_path is not None and not complete:
                try:
                    os.unlink(backup_path)
                except OSError:
                    pass

    def load(self):
        """Übernimmt nur vollständig gültige Bibliotheken aus der JSON-Datei."""
        with self._lock:
            try:
                with open(STATE_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if not isinstance(data, dict) or not isinstance(data.get("topics"), dict):
                    raise ValueError("Invalid library structure")
                loaded_topics = {}
                for topic, docs in data["topics"].items():
                    if not isinstance(docs, list):
                        raise ValueError("Invalid document list")
                    loaded_docs = []
                    for doc in docs:
                        if not isinstance(doc, dict):
                            raise ValueError("Invalid document record")
                        path = doc.get("path")
                        read = doc.get("read", False)
                        if not isinstance(path, str) or not path or not isinstance(read, bool):
                            raise ValueError("Invalid path or read status")
                        loaded_docs.append({**doc, "read": read})
                    loaded_topics[topic] = _dedupe_topic_docs(loaded_docs)
                ct = data.get("current_topic")
                self.topics = loaded_topics
                self.current_topic = ct if isinstance(ct, str) and ct in loaded_topics else None
                self.load_failed = False
                self.recovery_path = None
            except FileNotFoundError:
                return
            except (OSError, ValueError):
                # Auch ungültiges UTF-8 darf die vorhandene Bibliothek nicht ersetzen.
                self.load_failed = True
                self._preserve_unreadable_state()
                return

    def save(self, *, retry_recovery: bool = False) -> bool:
        """Speichert den aktuellen Zustand in die JSON-Datei (thread-sicher).

        Erst eine vollständige temporäre Datei schreiben, dann atomar ersetzen.
        Der Lock schützt den Zustand bis zur Veröffentlichung des Schnappschusses.
        Gibt False zurück, wenn Speichern fehlschlägt oder die Sicherung fehlt.
        Nur ein ausdrücklicher Wiederholungsversuch darf die Sicherung erneut anlegen.
        """
        with self._lock:
            if self.load_failed and self.recovery_path is None:
                if retry_recovery:
                    self._preserve_unreadable_state()
                if self.recovery_path is None:
                    return False
            temporary_path = None
            descriptor = None
            try:
                serialized = json.dumps(
                    {"topics": self.topics, "current_topic": self.current_topic},
                    ensure_ascii=False,
                    indent=2,
                )
                serialized.encode("utf-8")
                destination = os.path.abspath(STATE_FILE)
                descriptor, temporary_path = tempfile.mkstemp(
                    prefix=".dokureader-state-", suffix=".tmp",
                    dir=os.path.dirname(destination),
                )
                stream = os.fdopen(descriptor, "w", encoding="utf-8")
                descriptor = None  # Der Stream übernimmt den Dateideskriptor.
                with stream as f:
                    f.write(serialized)
                    # Wie Export und Sammel-PDF: Daten erst auf den Datenträger, dann
                    # ersetzen — sonst droht nach Stromausfall eine leere Bibliothek.
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temporary_path, destination)
                return True
            except (OSError, TypeError, ValueError):
                return False
            finally:
                if descriptor is not None:
                    os.close(descriptor)
                if temporary_path is not None:
                    try:
                        os.unlink(temporary_path)
                    except OSError:
                        pass

    def ensure_topic(self, topic: str):
        """
        Stellt sicher, dass ein Thema existiert (erstellt leere Liste falls nicht vorhanden).

        Args:
            topic: Name des Themas
        """
        with self._lock:
            if topic not in self.topics:
                self.topics[topic] = []

    def add_docs(self, topic: str, paths) -> int:
        """
        Fügt Dokumente zu einem Thema hinzu (nur unterstützte Dateitypen, keine Duplikate).

        Args:
            topic: Name des Themas
            paths: Liste von Dateipfaden

        Returns:
            Anzahl der tatsächlich hinzugefügten Dokumente
        """
        with self._lock:
            if topic not in self.topics:
                self.topics[topic] = []
            known_keys = {
                _canonical_topic_doc_key(d["path"])
                for d in self.topics[topic]
                if isinstance(d.get("path"), str) and d["path"]
            }
            added = 0
            for p in paths:
                if not isinstance(p, str) or not p:
                    continue
                key = _canonical_topic_doc_key(p)
                if key not in known_keys and os.path.isfile(p) and Path(p).suffix.lower() in SUPPORTED_EXTS:
                    self.topics[topic].append({"path": p, "read": False})
                    known_keys.add(key)
                    added += 1
            return added

    def remove_doc(self, topic: str, path: str):
        """
        Entfernt ein Dokument aus einem Thema.

        Args:
            topic: Name des Themas
            path: Pfad des zu entfernenden Dokuments
        """
        target_key = _canonical_topic_doc_key(path)
        with self._lock:
            self.topics[topic] = [
                d for d in self.topics.get(topic, [])
                if _canonical_topic_doc_key(str(d.get("path", ""))) != target_key
            ]

    def set_read(self, topic: str, path: str, is_read: bool):
        """
        Setzt den Gelesen-Status eines Dokuments.

        Args:
            topic: Name des Themas
            path: Pfad des Dokuments
            is_read: True = gelesen, False = ungelesen
        """
        target_key = _canonical_topic_doc_key(path)
        with self._lock:
            for d in self.topics.get(topic, []):
                if _canonical_topic_doc_key(str(d.get("path", ""))) == target_key:
                    d["read"] = is_read

    def all_document_paths(self) -> list[str]:
        """Gibt alle Originalpfade unter dem Zustandslock zurück, unabhängig vom Filter."""
        with self._lock:
            return [doc["path"] for docs in self.topics.values() for doc in docs]

    def collection_snapshot(self, topic: str) -> tuple[list[dict], list[str]]:
        """Fixiert Dokumentdaten und geschützte Originalpfade für einen Export."""
        with self._lock:
            return (
                _dedupe_topic_docs(self.topics.get(topic, [])),
                [doc["path"] for docs in self.topics.values() for doc in docs],
            )

    def publish_collection_pdf(self, temporary_path, destination, original_paths) -> bool:
        """Prüft Originalziele und veröffentlicht unter derselben Zustandssperre."""
        with self._lock:
            protected = list(original_paths) + [
                doc["path"] for docs in self.topics.values() for doc in docs
            ]
            if is_original_document(destination, protected):
                return False
            os.replace(temporary_path, destination)
            return True

    def list_docs(self, topic: str):
        """
        Gibt eine Kopie aller Dokumente eines Themas zurück (thread-sicher).

        Args:
            topic: Name des Themas

        Returns:
            Liste von Dokumenten (dicts mit 'path' und 'read')
        """
        with self._lock:
            return list(self.topics.get(topic, []))

    def rename_topic(self, old: str, new: str) -> bool:
        """
        Benennt ein Thema atomar um (thread-sicher).

        Args:
            old: Bisheriger Themenname
            new: Neuer Themenname

        Returns:
            True bei Erfolg (auch bei gleichem Namen), False wenn old fehlt
            oder new bereits ein anderes Thema bezeichnet.
        """
        with self._lock:
            if old not in self.topics:
                return False
            if old == new:
                return True
            if new in self.topics:
                return False
            self.topics[new] = self.topics.pop(old)
            if self.current_topic == old:
                self.current_topic = new
            return True

    def remove_topic(self, topic: str):
        """
        Entfernt ein Thema atomar (thread-sicher).

        Args:
            topic: Name des zu entfernenden Themas
        """
        with self._lock:
            self.topics.pop(topic, None)
            if self.current_topic == topic:
                self.current_topic = None

    def reconcile_from_export(self, payload: dict) -> dict[str, int]:
        """Übernimmt Gelesen-Markierungen aus einem `dokureader-library-v1`-Payload thread-sicher.

        Es werden ausschließlich `read`-Flags bereits vorhandener `(Thema, Pfad)`-Einträge
        aktualisiert; weder werden fremde Pfade angelegt noch lokale Einträge oder Dateien gelöscht.
        """
        validate_library_export_payload(payload)
        with self._lock:
            summary = reconcile_library_export_payload(self.topics, payload)
            incoming_topic = payload.get("current_topic")
            if (
                self.current_topic is None
                and isinstance(incoming_topic, str)
                and incoming_topic in self.topics
            ):
                self.current_topic = incoming_topic
            return summary


def _post_ui(window, callback):
    """Worker übergeben UI-Arbeit ohne Tk-Aufruf an den Anwendungsthread."""
    callbacks = getattr(window, "_ui_callbacks", None)
    if callbacks is not None and threading.get_ident() != window._ui_thread_id:
        callbacks.put(callback)
    else:
        window.after(0, callback)


def _save_library_state(window, *, retry_recovery: bool = False) -> bool:
    """Report failed GUI persistence while retaining the current in-memory edits."""
    state = window.state_model
    previous_recovery = getattr(state, "recovery_path", None)
    saved = (state.save(retry_recovery=True) if retry_recovery else state.save()) is not False
    status = getattr(window, "save_status_label", None)
    if status is not None:
        status.configure(text=("Bibliothek gespeichert." if saved else "Änderungen noch nicht gespeichert."))
    if not saved:
        recovery = getattr(state, "recovery_path", None)
        recovery_detail = f"\nSicherung der ursprünglichen Datei:\n{recovery}" if recovery else ""
        messagebox.showerror(
            "Bibliothek nicht gespeichert",
            "Die Änderungen konnten nicht gespeichert werden. Sie bleiben im geöffneten Fenster erhalten.\n"
            "Prüfen Sie freien Speicherplatz, Zugriffsrechte und den Hinweis zur Sicherung.\n"
            "Versuchen Sie danach mit „Bibliothek speichern“ oder Strg+S erneut zu speichern."
            + recovery_detail,
            parent=window,
        )
    elif retry_recovery and previous_recovery is None and getattr(state, "recovery_path", None):
        messagebox.showinfo(
            "Sicherung erstellt",
            "Die ursprüngliche Bibliotheksdatei wurde unverändert gesichert:\n"
            f"{state.recovery_path}",
            parent=window,
        )
    return saved


class App(tk.Tk if not TKDND_AVAILABLE else tkdnd.Tk):
    """
    Hauptanwendung der Dokumentenbibliothek.

    Verwaltet Themen und Dokumente über eine dreispaltige GUI:
    - Links: Themenliste mit Verwaltungsbuttons
    - Mitte: Dokumentenliste (sortierbar) mit Drag-&-Drop-Unterstützung
    - Rechts: Vorschau und Sammel-PDF-Export
    """

    def __init__(self):
        """Initialisiert die App: Fenster konfigurieren, State laden, GUI aufbauen."""
        super().__init__()
        self._a11y_registry: dict[str, dict[str, object]] = {}
        self._ui_thread_id = threading.get_ident()
        self._ui_callbacks = queue.SimpleQueue()
        self._collection_thread = None
        self._close_requested = False
        self.title(APP_NAME)
        self.geometry("1400x840")
        self.minsize(1100, 720)
        self._apply_window_icon()
        self._theme = self._build_theme()
        self.configure(bg=self._theme["window_bg"])
        self._configure_styles()

        self.state_model = State()
        self.state_model.load()

        self._build_ui()
        self._reload_topics()
        if self.state_model.current_topic:
            self._select_topic(self.state_model.current_topic)

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<Control-s>", self.save_library)
        self.bind("<Control-S>", self.save_library)
        if self.state_model.load_failed:
            if self.state_model.recovery_path:
                detail = ("Die beschädigte Datei wurde unverändert gesichert:\n"
                          f"{self.state_model.recovery_path}\n\n"
                          "Sie können eine neue Bibliothek anlegen. Die Sicherung bleibt erhalten.")
            else:
                detail = ("Die beschädigte oder unlesbare Datei konnte nicht gesichert werden:\n"
                          f"{STATE_FILE}\n\n"
                          "Speichern ist gesperrt. Sichern Sie die Datei und prüfen Sie die Zugriffsrechte.")
            messagebox.showwarning("Bibliothek konnte nicht geladen werden", detail, parent=self)

    def _register_accessibility(self, key: str, widget, *, name: str, description: str, role: str, focusable: bool):
        """Registriert ein Widget im metadata-first-A11y-Vertrag."""
        self._a11y_registry[key] = apply_accessibility_metadata(
            widget,
            name=name,
            description=description,
            role=role,
            focusable=focusable,
        )
        return widget

    def _apply_window_icon(self):
        """Setzt nach Möglichkeit das Windows-App-Icon aus dem Projektordner."""
        icon_path = Path(__file__).with_name("DokuReader.ico")
        if not icon_path.exists():
            return
        try:
            self.iconbitmap(default=str(icon_path))
        except tk.TclError:
            pass

    def _build_theme(self) -> dict[str, str]:
        """Definiert die Farb- und Stilwerte für den ersten UI-Refresh-Slice."""
        return {
            "window_bg": "#eef1f6",
            "shell_bg": "#f7f8fb",
            "card_bg": "#ffffff",
            "card_alt_bg": "#f4f6fb",
            "border": "#d6dce8",
            "text": "#172033",
            "muted": "#5f6c86",
            "accent": "#275efe",
            "accent_soft": "#eaf0ff",
            "success": "#0d6b42",
            "success_soft": "#e6f5ec",
            "preview_bg": "#fbfcfe",
            "preview_text_bg": "#f8f9fc",
            "button_neutral": "#edf1f7",
            "button_neutral_hover": "#e4eaf4",
        }

    def _configure_styles(self):
        """Konfiguriert eine ruhige, modernere Tk/ttk-Oberfläche."""
        style = ttk.Style(self)
        try:
            if "clam" in style.theme_names():
                style.theme_use("clam")
        except tk.TclError:
            pass

        self.option_add("*TCombobox*Listbox*Font", "TkDefaultFont 10")

        style.configure("Shell.TFrame", background=self._theme["shell_bg"])
        style.configure("Column.TFrame", background=self._theme["card_bg"])
        style.configure("Toolbar.TFrame", background=self._theme["card_bg"])
        style.configure("SectionTitle.TLabel", background=self._theme["card_bg"], foreground=self._theme["text"], font=("TkDefaultFont", 11, "bold"))
        style.configure("SectionSubtitle.TLabel", background=self._theme["card_bg"], foreground=self._theme["muted"], font=("TkDefaultFont", 9))
        style.configure("Hero.TFrame", background=self._theme["shell_bg"])
        style.configure("HeroTitle.TLabel", background=self._theme["shell_bg"], foreground=self._theme["text"], font=("TkDefaultFont", 20, "bold"))
        style.configure("HeroSubtitle.TLabel", background=self._theme["shell_bg"], foreground=self._theme["muted"], font=("TkDefaultFont", 10))
        style.configure("HeroBadge.TLabel", background=self._theme["accent_soft"], foreground=self._theme["accent"], font=("TkDefaultFont", 9, "bold"), padding=(10, 4))
        style.configure("TLabel", background=self._theme["card_bg"], foreground=self._theme["text"])
        style.configure("TButton", background=self._theme["button_neutral"], foreground=self._theme["text"], bordercolor=self._theme["border"], focusthickness=1, focuscolor=self._theme["accent"], padding=(12, 7))
        style.map("TButton", background=[("active", self._theme["button_neutral_hover"])], bordercolor=[("focus", self._theme["accent"])])
        style.configure("Accent.TButton", background=self._theme["accent"], foreground="#ffffff", bordercolor=self._theme["accent"], padding=(12, 7))
        style.map("Accent.TButton", background=[("active", "#1e4ed8")], foreground=[("disabled", "#d7dff7")])
        style.configure("Treeview", background=self._theme["card_bg"], fieldbackground=self._theme["card_bg"], foreground=self._theme["text"], bordercolor=self._theme["border"], rowheight=26)
        style.configure("Treeview.Heading", background=self._theme["card_alt_bg"], foreground=self._theme["text"], bordercolor=self._theme["border"], relief="flat", font=("TkDefaultFont", 9, "bold"))
        style.map("Treeview", background=[("selected", self._theme["accent_soft"])], foreground=[("selected", self._theme["text"])])
        style.map("Treeview.Heading", background=[("active", self._theme["button_neutral_hover"])])
        style.configure("Card.TLabelframe", background=self._theme["card_bg"], bordercolor=self._theme["border"], relief="solid")
        style.configure("Card.TLabelframe.Label", background=self._theme["card_bg"], foreground=self._theme["text"], font=("TkDefaultFont", 10, "bold"))
        style.configure("TRadiobutton", background=self._theme["card_bg"], foreground=self._theme["text"], padding=(2, 2))
        style.map("TRadiobutton", background=[("active", self._theme["card_bg"])])
        style.configure("App.Horizontal.TPanedwindow", background=self._theme["shell_bg"], sashrelief="flat", sashwidth=10)

    def _build_section_header(self, parent, title: str, subtitle: str | None = None):
        """Rendert eine einheitliche Abschnittsüberschrift mit optionalem Untertitel."""
        wrapper = ttk.Frame(parent, style="Column.TFrame")
        wrapper.pack(fill=tk.X, padx=14, pady=(14, 6))
        ttk.Label(wrapper, text=title, style="SectionTitle.TLabel").pack(anchor="w")
        if subtitle:
            ttk.Label(wrapper, text=subtitle, style="SectionSubtitle.TLabel", wraplength=340, justify="left").pack(anchor="w", pady=(2, 0))
        return wrapper

    def _build_ui(self):
        """Erstellt alle GUI-Widgets (PanedWindow, Themenliste, Dokumententree, Vorschau, Export)."""
        shell = ttk.Frame(self, style="Shell.TFrame", padding=(18, 16, 18, 18))
        shell.pack(fill=tk.BOTH, expand=True)

        hero = ttk.Frame(shell, style="Hero.TFrame")
        hero.pack(fill=tk.X, pady=(0, 14))
        hero_copy = ttk.Frame(hero, style="Hero.TFrame")
        hero_copy.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.app_title_label = ttk.Label(hero_copy, text="DokuReader", style="HeroTitle.TLabel")
        self.app_title_label.pack(anchor="w")
        self._register_accessibility(
            "app_title",
            self.app_title_label,
            name="DokuReader",
            description="Lokale Dokumentenbibliothek",
            role="heading",
            focusable=False,
        )
        self.app_subtitle_label = ttk.Label(
            hero_copy,
            text="Lokale Dokumentbibliothek mit Lesestatus, Vorschau und ruhigem Arbeitsfluss.",
            style="HeroSubtitle.TLabel",
        )
        self.app_subtitle_label.pack(anchor="w", pady=(4, 0))
        self._register_accessibility(
            "app_subtitle",
            self.app_subtitle_label,
            name="DokuReader Beschreibung",
            description="Lokale Bibliothek mit Lesestatus, Vorschau und Export",
            role="description",
            focusable=False,
        )
        self.hero_badge_label = ttk.Label(hero, text="Desktop-Refresh", style="HeroBadge.TLabel")
        self.hero_badge_label.pack(side=tk.RIGHT, anchor="n")
        self._register_accessibility(
            "hero_badge",
            self.hero_badge_label,
            name="Desktop-Refresh",
            description="Aktueller Desktop-Oberflächenstand",
            role="status",
            focusable=False,
        )

        save_bar = ttk.Frame(shell, style="Toolbar.TFrame")
        save_bar.pack(fill=tk.X, pady=(0, 10))
        self.save_status_label = ttk.Label(save_bar, text="Bereit.", style="SectionSubtitle.TLabel")
        self.save_status_label.pack(side=tk.LEFT)
        self._register_accessibility(
            "library_save_status", self.save_status_label,
            name="Speicherstatus der Bibliothek",
            description="Zeigt an, ob Änderungen gespeichert wurden oder noch ungespeichert sind",
            role="status", focusable=False,
        )
        self.save_library_button = ttk.Button(
            save_bar, text="Bibliothek speichern (Strg+S)", command=self.save_library,
        )
        self.save_library_button.pack(side=tk.RIGHT)
        self._register_accessibility(
            "library_save", self.save_library_button,
            name="Bibliothek speichern",
            description="Speichert die Bibliothek oder versucht es nach einem Speicherfehler erneut",
            role="button", focusable=True,
        )

        paned = ttk.Panedwindow(shell, orient=tk.HORIZONTAL, style="App.Horizontal.TPanedwindow")
        paned.pack(fill=tk.BOTH, expand=True)

        # Linke Spalte: Themen
        left = ttk.Frame(paned, style="Column.TFrame")
        paned.add(left, weight=1)
        self.topic_section_header = self._build_section_header(
            left,
            "Themen",
            "Strukturiere deine Leselisten nach Projekten, Fachgebieten oder Ordnern.",
        )
        self.topic_list = tk.Listbox(left)
        self.topic_list.configure(
            bg=self._theme["card_alt_bg"],
            fg=self._theme["text"],
            selectbackground=self._theme["accent"],
            selectforeground="#ffffff",
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=self._theme["border"],
            highlightcolor=self._theme["accent"],
            activestyle="none",
        )
        self.topic_list.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 10))
        self._register_accessibility(
            "topic_list",
            self.topic_list,
            name="Themenliste",
            description="Wähle ein Thema für die zugehörige Dokumentenliste",
            role="list",
            focusable=True,
        )
        self.topic_list.bind("<<ListboxSelect>>", self.on_topic_select)
        btns = ttk.Frame(left, style="Toolbar.TFrame")
        btns.pack(fill=tk.X, padx=14, pady=(0, 14))
        self.add_topic_button = ttk.Button(btns, text="Neu", command=self.add_topic, style="Accent.TButton")
        btns.columnconfigure(0, weight=1)
        btns.columnconfigure(1, weight=1)
        self.add_topic_button.grid(row=0, column=0, sticky="ew")
        self.rename_topic_button = ttk.Button(btns, text="Umbenennen", command=self.rename_topic)
        self.rename_topic_button.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.delete_topic_button = ttk.Button(btns, text="Löschen", command=self.delete_topic)
        self.delete_topic_button.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        self._register_accessibility("add_topic", self.add_topic_button, name="Thema neu", description="Legt ein neues Thema an", role="button", focusable=True)
        self._register_accessibility("rename_topic", self.rename_topic_button, name="Thema umbenennen", description="Benennt das ausgewählte Thema um", role="button", focusable=True)
        self._register_accessibility("delete_topic", self.delete_topic_button, name="Thema löschen", description="Löscht das ausgewählte Thema; Originaldateien bleiben erhalten", role="button", focusable=True)

        # Mitte: Dokumente
        center = ttk.Frame(paned, style="Column.TFrame")
        paned.add(center, weight=3)
        self.document_section_header = self._build_section_header(
            center,
            "Dokumente im Thema",
            "Suche, sortiere und markiere Einträge direkt aus der Bibliothek heraus.",
        )

        # Suchleiste
        search_frame = ttk.Frame(center, style="Toolbar.TFrame")
        search_frame.pack(fill=tk.X, padx=14, pady=(0, 8))
        self.search_label = ttk.Label(search_frame, text="Suche:")
        self.search_label.pack(side=tk.LEFT, padx=(0, 4))
        self._register_accessibility(
            "search_label",
            self.search_label,
            name="Suche",
            description="Beschriftung des Dokumente-Suchfelds",
            role="label",
            focusable=False,
        )
        self._search_var = tk.StringVar()
        self._search_var.trace_add("write", self._on_search_changed)
        self.search_entry = ttk.Entry(search_frame, textvariable=self._search_var)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.search_entry.bind("<Escape>", self.clear_search)
        self._register_accessibility(
            "search_entry",
            self.search_entry,
            name="Dokumente suchen",
            description="Filtert die Dokumente des ausgewählten Themas nach Dateiname; Escape leert die Suche",
            role="searchbox",
            focusable=True,
        )
        self.clear_search_button = ttk.Button(
            search_frame,
            text="Leeren",
            width=8,
            command=self.clear_search,
        )
        self.clear_search_button.pack(side=tk.LEFT, padx=(4, 0))
        self._register_accessibility(
            "clear_search",
            self.clear_search_button,
            name="Suche leeren",
            description="Entfernt den Suchfilter und setzt den Fokus zurück ins Suchfeld",
            role="button",
            focusable=True,
        )
        self._update_search_controls()

        self.doc_tree = ttk.Treeview(center, columns=("typ", "größe"), show="tree headings", selectmode="browse")
        self.doc_tree.heading("#0", text="Name", anchor="w",
                              command=lambda: self._sort_docs("name"))
        self.doc_tree.heading("typ", text="Typ",
                              command=lambda: self._sort_docs("typ"))
        self.doc_tree.heading("größe", text="Größe",
                              command=lambda: self._sort_docs("größe"))
        self.doc_tree.column("#0", width=550, anchor="w")
        self.doc_tree.column("typ", width=100, anchor="w")
        self.doc_tree.column("größe", width=100, anchor="e")
        self.doc_tree.pack(fill=tk.BOTH, expand=True, padx=14, pady=(0, 8))
        self._register_accessibility(
            "document_list",
            self.doc_tree,
            name="Dokumentenliste",
            description="Dokumente des Themas; Enter öffnet die Datei, Shift+F10 öffnet Aktionen",
            role="list",
            focusable=True,
        )
        self._sort_key = "name"
        self._sort_reverse = False

        # Tag für gelesene Einträge: grün + fett
        self.doc_tree.tag_configure(
            "read",
            foreground=self._theme["success"],
            background=self._theme["success_soft"],
            font=("TkDefaultFont", 9, "bold"),
        )
        # Optionaler Hintergrund statt Textfarbe:
        # self.doc_tree.tag_configure("read", background="#d9f7d9")

        # Binds
        self.doc_tree.bind("<Button-3>", self.on_doc_right_click)
        self.doc_tree.bind("<Double-1>", self.on_doc_double_click)
        self.doc_tree.bind("<<TreeviewSelect>>", self.on_doc_select)
        self.doc_tree.bind("<Shift-F10>", self.open_selected_doc_menu)
        self.doc_tree.bind("<Menu>", self.open_selected_doc_menu)
        self.doc_tree.bind("<Return>", self.on_doc_double_click)
        self.doc_tree.bind("<KP_Enter>", self.on_doc_double_click)

        # Drag & Drop
        addbar = ttk.Frame(center, style="Toolbar.TFrame")
        addbar.pack(fill=tk.X, padx=14, pady=(0, 14))
        self.doc_actions_button = ttk.Button(
            addbar,
            text="Aktionen…",
            command=self.open_selected_doc_menu,
            state="disabled",
        )
        self.doc_actions_button.pack(side=tk.LEFT)
        self._register_accessibility(
            "document_actions",
            self.doc_actions_button,
            name="Dokumentaktionen",
            description="Öffnet Aktionen für das ausgewählte Dokument; ohne Auswahl deaktiviert",
            role="button",
            focusable=True,
        )
        self.add_files_button = ttk.Button(addbar, text="Hinzufügen", command=self.add_files_dialog, style="Accent.TButton")
        self.add_files_button.pack(side=tk.RIGHT)
        self._register_accessibility(
            "add_files",
            self.add_files_button,
            name="Dateien hinzufügen",
            description="Öffnet einen Dateidialog oder nimmt Dateien per Drag-and-drop auf",
            role="button",
            focusable=True,
        )
        self.doc_state_label = ttk.Label(
            center,
            text="Wähle zuerst ein Thema; danach kannst du Dateien hinzufügen oder hierher ziehen.",
            style="SectionSubtitle.TLabel",
            anchor="w",
        )
        self.doc_state_label.pack(fill=tk.X, padx=14, pady=(0, 5), before=addbar)
        self._register_accessibility(
            "document_state",
            self.doc_state_label,
            name="Dokumentenstatus",
            description="Erklärt leere, gefilterte und Drag-and-drop-Zustände der Dokumentenliste",
            role="status",
            focusable=False,
        )
        if TKDND_AVAILABLE:
            self.doc_tree.drop_target_register('*')  # type: ignore
            self.doc_tree.dnd_bind('<<Drop>>', self.on_drop)  # type: ignore

        # Rechte Spalte: Vorschau + Export
        right = ttk.Frame(paned, style="Column.TFrame")
        right.columnconfigure(0, weight=1)
        # Vorschauflächen geben bei kleinen Fenstern Platz für die Exportaktionen frei.
        right.rowconfigure(1, weight=1, minsize=80)
        right.rowconfigure(3, weight=1, minsize=40)
        paned.add(right, weight=2)
        self.preview_section_header = self._build_section_header(
            right,
            "Vorschau",
            "Prüfe Inhalte und exportiere nur den Stand, den du wirklich weitergeben willst.",
        )
        self.preview_section_header.pack_forget()
        self.preview_section_header.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 6))
        self.preview = tk.Canvas(
            right,
            bg=self._theme["preview_bg"],
            height=220,
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=self._theme["border"],
        )
        self.preview.grid(row=1, column=0, sticky="nsew", padx=14, pady=(0, 8))
        self._register_accessibility(
            "preview_canvas",
            self.preview,
            name="Vorschaubildfläche",
            description="Zeigt eine Bild- oder Dokumentvorschau, wenn verfügbar",
            role="presentation",
            focusable=False,
        )
        self.preview_state_label = ttk.Label(
            right,
            text="Keine Datei ausgewählt.",
            style="SectionSubtitle.TLabel",
            anchor="w",
        )
        self.preview_state_label.grid(row=2, column=0, sticky="ew", padx=14, pady=(0, 4))
        self._register_accessibility(
            "preview_state",
            self.preview_state_label,
            name="Vorschau-Status",
            description="Erklärt Vorschau-, Leer- und Fehlerzustände",
            role="status",
            focusable=False,
        )
        self.preview_text = tk.Text(right, height=6, wrap="word", state="disabled")
        self.preview_text.configure(
            bg=self._theme["preview_text_bg"],
            fg=self._theme["text"],
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground=self._theme["border"],
            highlightcolor=self._theme["accent"],
            insertbackground=self._theme["text"],
            padx=8,
            pady=8,
        )
        self.preview_text.grid(row=3, column=0, sticky="nsew", padx=14, pady=(0, 8))
        self._register_accessibility(
            "preview_text",
            self.preview_text,
            name="Vorschautext",
            description="Nicht editierbare Text- und Metadatenvorschau des ausgewählten Dokuments",
            role="document",
            focusable=True,
        )

        export_frame = ttk.LabelFrame(right, text="Sammel-PDF", style="Card.TLabelframe")
        export_frame.grid(row=4, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._register_accessibility(
            "collection_export_frame",
            export_frame,
            name="Sammel-PDF",
            description="Filter und Aktion für den Sammel-PDF-Export",
            role="group",
            focusable=False,
        )
        self.filter_var = tk.StringVar(value="alle")
        self.filter_var.trace_add("write", self._on_collection_filter_changed)
        collection_controls_row = ttk.Frame(export_frame, style="Toolbar.TFrame")
        collection_controls_row.pack(fill=tk.X)
        self.collection_filter_buttons = [
            ttk.Radiobutton(collection_controls_row, text="Alle", variable=self.filter_var, value="alle"),
            ttk.Radiobutton(collection_controls_row, text="Gelesene", variable=self.filter_var, value="gelesene"),
            ttk.Radiobutton(collection_controls_row, text="Ungelesene", variable=self.filter_var, value="ungelesene"),
        ]
        for button in self.collection_filter_buttons:
            button.pack(side=tk.LEFT, padx=5, pady=4)
        filter_metadata = (
            ("all_documents", "Alle Dokumente", "Exportiert alle Dokumente des Themas", "radio"),
            ("read_documents", "Gelesene Dokumente", "Beschränkt den Export auf gelesene Dokumente", "radio"),
            ("unread_documents", "Ungelesene Dokumente", "Beschränkt den Export auf ungelesene Dokumente", "radio"),
        )
        for (key, name, description, role), button in zip(filter_metadata, self.collection_filter_buttons):
            self._register_accessibility(key, button, name=name, description=description, role=role, focusable=True)
        self.collection_export_button = ttk.Button(
            collection_controls_row,
            text="Sammel-PDF erzeugen",
            command=self.create_collection_pdf,
            style="Accent.TButton",
        )
        self.collection_export_button.pack(side=tk.RIGHT, padx=5, pady=4)
        self._register_accessibility(
            "collection_export",
            self.collection_export_button,
            name="Sammel-PDF erzeugen",
            description="Erzeugt ein PDF aus der gewählten Dokumentmenge; ohne passende Dokumente deaktiviert",
            role="button",
            focusable=True,
        )
        self.collection_export_hint_label = ttk.Label(
            export_frame,
            text="Wähle zuerst ein Thema mit passenden Dokumenten aus.",
            style="SectionSubtitle.TLabel",
        )
        self.collection_export_hint_label.pack(anchor="w", padx=8, pady=(0, 5))
        self._register_accessibility(
            "collection_export_status",
            self.collection_export_hint_label,
            name="Sammel-PDF-Status",
            description="Erklärt die aktuelle Exportverfügbarkeit",
            role="status",
            focusable=False,
        )

        library_export_frame = ttk.LabelFrame(right, text="Bibliothek (JSON)", style="Card.TLabelframe")
        library_export_frame.grid(row=5, column=0, sticky="ew", padx=14, pady=(0, 8))
        self._register_accessibility(
            "library_export_frame",
            library_export_frame,
            name="Bibliothek JSON",
            description="Exportiert Metadaten und Lesestatus ohne Dokumentinhalte",
            role="group",
            focusable=False,
        )
        self.library_export_desc_label = ttk.Label(
            library_export_frame,
            text="Exportiert Themen, Pfade, Metadaten und Lesestatus ohne Dokumentinhalte.",
            wraplength=340,
            justify="left",
        )
        self.library_export_desc_label.pack(anchor="w", padx=8, pady=(5, 3))
        self._register_accessibility(
            "library_export_description",
            self.library_export_desc_label,
            name="Bibliothek JSON Beschreibung",
            description="Erklärender Text zum Metadatenexport und Statusabgleich",
            role="description",
            focusable=False,
        )
        library_json_actions = ttk.Frame(library_export_frame, style="Toolbar.TFrame")
        library_json_actions.pack(fill=tk.X, padx=8, pady=(0, 5))
        self.library_import_button = ttk.Button(
            library_json_actions,
            text="Status importieren…",
            command=self.import_library_json,
        )
        self.library_import_button.pack(side=tk.LEFT)
        self._register_accessibility(
            "library_import",
            self.library_import_button,
            name="Lesestatus aus JSON importieren",
            description="Übernimmt Gelesen-Markierungen aus einer dokureader-library-v1-Datei für vorhandene Einträge",
            role="button",
            focusable=True,
        )
        self.library_export_button = ttk.Button(
            library_json_actions,
            text="JSON-Export…",
            command=self.export_library_json,
            style="Accent.TButton",
        )
        self.library_export_button.pack(side=tk.RIGHT)
        self._register_accessibility(
            "library_export",
            self.library_export_button,
            name="Bibliothek als JSON exportieren",
            description="Öffnet einen Speicherndialog für den Metadaten- und Lesestatus-Export",
            role="button",
            focusable=True,
        )

        # Kontextmenü
        self.doc_menu = tk.Menu(self, tearoff=0)
        self.doc_menu.add_command(label="Als gelesen markieren", command=lambda: self.set_selected_read(True))
        self.doc_menu.add_command(label="Gelesen-Markierung entfernen", command=lambda: self.set_selected_read(False))
        self.doc_menu.add_separator()
        self.doc_menu.add_command(label="Aus Bibliothek entfernen", command=self.remove_selected_doc)

    # Themen-Handling
    def _reload_topics(self):
        """Aktualisiert die Themenliste aus dem State (alphabetisch sortiert)."""
        self.topic_list.delete(0, tk.END)
        for t in sorted(self.state_model.topics.keys(), key=str.lower):
            self.topic_list.insert(tk.END, t)

    def _on_search_changed(self, *_args):
        """Aktualisiert Trefferliste und Suchleisten-Status bei Eingaben."""
        self._reload_docs()
        self._update_search_controls()

    def _update_search_controls(self):
        """Aktiviert die Leeren-Schaltfläche nur bei aktiver Suche."""
        if not hasattr(self, "clear_search_button"):
            return
        has_query = bool(self._search_var.get().strip())
        self.clear_search_button.state(["!disabled"] if has_query else ["disabled"])

    def _update_doc_action_controls(self):
        """Aktiviert Dokumentaktionen nur bei ausgewähltem Dokument."""
        if not hasattr(self, "doc_actions_button"):
            return
        has_selection = bool(self.doc_tree.selection())
        self.doc_actions_button.state(["!disabled"] if has_selection else ["disabled"])

    def _on_collection_filter_changed(self, *_args):
        """Aktualisiert den Sammel-PDF-Zustand bei Filterwechseln."""
        self._update_collection_export_controls()

    def _matching_collection_docs(self) -> list[dict]:
        """Liefert die zur aktuellen Exportauswahl passenden Dokumente."""
        topic = self.state_model.current_topic
        if not topic:
            return []
        docs = _dedupe_topic_docs(self.state_model.list_docs(topic))
        filter_mode = self.filter_var.get()
        if filter_mode == "gelesene":
            return [d for d in docs if d.get("read")]
        if filter_mode == "ungelesene":
            return [d for d in docs if not d.get("read")]
        return docs

    def _update_collection_export_controls(self):
        """Spiegelt Export-Verfügbarkeit direkt im UI statt erst nach dem Klick."""
        if not hasattr(self, "collection_export_button"):
            return
        topic = self.state_model.current_topic
        if not topic:
            hint = "Wähle zuerst ein Thema mit passenden Dokumenten aus."
            enabled = False
        else:
            matching_docs = self._matching_collection_docs()
            if matching_docs:
                filter_labels = {
                    "alle": "alle",
                    "gelesene": "gelesenen",
                    "ungelesene": "ungelesenen",
                }
                if len(matching_docs) == 1:
                    hint = f"Exportiert 1 Dokument aus „{topic}“."
                else:
                    hint = (
                        f"Exportiert {len(matching_docs)} "
                        f"{filter_labels.get(self.filter_var.get(), 'alle')} "
                        f"Dokumente aus „{topic}“."
                    )
                enabled = True
            else:
                empty_labels = {
                    "alle": f"Im Thema „{topic}“ sind noch keine Dokumente.",
                    "gelesene": f"Im Thema „{topic}“ gibt es noch keine gelesenen Dokumente.",
                    "ungelesene": f"Im Thema „{topic}“ gibt es noch keine ungelesenen Dokumente.",
                }
                hint = empty_labels.get(self.filter_var.get(), f"Im Thema „{topic}“ sind noch keine Dokumente.")
                enabled = False

        self.collection_export_hint_label.configure(text=hint)
        if self._collection_thread is not None:
            enabled = False
            self.collection_export_hint_label.configure(
                text=("Export läuft. Das Fenster schließt nach Abschluss."
                      if self._close_requested else "Sammel-PDF wird erstellt …"),
            )
        self.collection_export_button.state(["!disabled"] if enabled else ["disabled"])
        for button in self.collection_filter_buttons:
            button.state(["!disabled"] if topic and self._collection_thread is None else ["disabled"])

    def _set_document_state(self, text: str) -> None:
        """Setzt den sichtbaren und semantischen Dokumentlistenstatus."""
        if hasattr(self, "doc_state_label"):
            self.doc_state_label.configure(text=text)

    def _set_preview_text(self, text: str) -> None:
        """Schreibt Vorschautext kontrolliert in das nicht editierbare Textfeld."""
        self.preview_text.configure(state="normal")
        self.preview_text.delete("1.0", tk.END)
        if text:
            self.preview_text.insert("1.0", text)
        self.preview_text.configure(state="disabled")

    def _set_preview_state(self, text: str) -> None:
        """Aktualisiert den kurzen Status oberhalb der Vorschautextfläche."""
        if hasattr(self, "preview_state_label"):
            self.preview_state_label.configure(text=text)

    def clear_search(self, _event=None):
        """Leert die Suche tastaturfreundlich und behält den Fokus im Suchfeld."""
        self._search_var.set("")
        if hasattr(self, "search_entry"):
            self.search_entry.focus_set()
        return "break"

    def _select_topic(self, topic: str):
        """Setzt das aktuelle Thema, markiert es in der Liste und lädt die Dokumente.

        Umbenennen/Löschen lesen die Listenauswahl: ohne Markierung blieben sie direkt
        nach „Neues Thema“ oder nach dem Start ohne Wirkung.
        """
        self.state_model.current_topic = topic
        names = list(self.topic_list.get(0, tk.END))
        if topic in names:
            index = names.index(topic)
            self.topic_list.selection_clear(0, tk.END)
            self.topic_list.selection_set(index)
            self.topic_list.see(index)
        self._reload_docs()

    def on_topic_select(self, _=None):
        """Callback: Thema in der Listbox ausgewählt; lädt zugehörige Dokumente und speichert State."""
        sel = self.topic_list.curselection()
        if not sel:
            return
        topic = self.topic_list.get(sel[0])
        self._select_topic(topic)
        _save_library_state(self)

    def add_topic(self):
        """Dialog zum Anlegen eines neuen Themas; prüft auf leeren Namen und Duplikate."""
        name = simpledialog.askstring("Neues Thema", "Name:")
        if not name:
            return
        name = name.strip()
        if not name:
            return
        if name in self.state_model.topics:
            messagebox.showwarning("Hinweis", "Thema existiert bereits.")
            return
        self.state_model.ensure_topic(name)
        self._reload_topics()
        self._select_topic(name)
        _save_library_state(self)

    def rename_topic(self):
        """Dialog zum Umbenennen des aktuell gewählten Themas; prüft auf Duplikate."""
        sel = self.topic_list.curselection()
        if not sel:
            return
        old = self.topic_list.get(sel[0])
        new = simpledialog.askstring("Thema umbenennen", "Neuer Name:", initialvalue=old)
        if not new:
            return
        new = new.strip()
        if not new or new == old:
            return
        if not self.state_model.rename_topic(old, new):
            messagebox.showwarning("Hinweis", "Ein Thema mit diesem Namen existiert bereits.")
            return
        self._reload_topics()
        self._select_topic(new)
        _save_library_state(self)

    def delete_topic(self):
        """Löscht das aktuell gewählte Thema nach Bestätigung (Originaldateien bleiben erhalten)."""
        sel = self.topic_list.curselection()
        if not sel:
            return
        topic = self.topic_list.get(sel[0])
        if messagebox.askyesno("Bestätigen", f"Thema '{topic}' entfernen? (Dateien bleiben am Originalort)"):
            self.state_model.remove_topic(topic)
            _save_library_state(self)
            self._reload_topics()
            self.doc_tree.delete(*self.doc_tree.get_children())
            self.clear_preview()

    # Dokumente-Handling
    def _sort_docs(self, key):
        """Sortiert Dokumente nach Spalte. Erneuter Klick kehrt Reihenfolge um."""
        if self._sort_key == key:
            self._sort_reverse = not self._sort_reverse
        else:
            self._sort_key = key
            self._sort_reverse = False
        self._reload_docs()

    def _reload_docs(self):
        """Füllt den Dokument-Treeview neu (aktuelle Sortierung und Suchfilter werden berücksichtigt)."""
        self.doc_tree.delete(*self.doc_tree.get_children())
        topic = self.state_model.current_topic
        if not topic:
            self._set_document_state("Wähle zuerst ein Thema; danach kannst du Dateien hinzufügen oder hierher ziehen.")
            self.clear_preview()
            self._update_doc_action_controls()
            self._update_collection_export_controls()
            return
        all_docs = _dedupe_topic_docs(self.state_model.list_docs(topic))
        docs = list(all_docs)
        # Suchfilter anwenden (case-insensitiv, nach Dateiname)
        search = getattr(self, "_search_var", None)
        query = ""
        if search:
            query = search.get().strip().lower()
            if query:
                docs = [d for d in docs if query in os.path.basename(d["path"]).lower()]
        # Sortierung anwenden
        sort_key = getattr(self, "_sort_key", "name")
        sort_reverse = getattr(self, "_sort_reverse", False)
        if sort_key == "name":
            docs.sort(key=lambda d: os.path.basename(d["path"]).lower(),
                      reverse=sort_reverse)
        elif sort_key == "typ":
            docs.sort(key=lambda d: Path(d["path"]).suffix.lower(),
                      reverse=sort_reverse)
        elif sort_key == "größe":
            def _size(d):
                try:
                    return os.path.getsize(d["path"])
                except OSError:
                    return 0
            docs.sort(key=_size, reverse=sort_reverse)
        for d in docs:
            path = d["path"]
            name = os.path.basename(path)
            ext = Path(path).suffix.lower()
            try:
                size = human_size(os.path.getsize(path))
            except OSError:
                size = "?"
            tags = ()
            if d.get("read"):
                tags = ("read",)
                name = "✓ " + name
            if self.doc_tree.exists(path):
                continue
            self.doc_tree.insert("", "end", iid=path, text=name,
                                 values=(ext[1:].upper(), size), tags=tags)
        if not all_docs:
            self._set_document_state(
                f"Im Thema „{topic}“ sind noch keine Dokumente. Nutze „Hinzufügen“ oder ziehe Dateien hierher."
            )
        elif not docs and query:
            self._set_document_state(f"Keine Treffer für „{query}“. Drücke Escape, um die Suche zu leeren.")
        else:
            visible_count = (
                "1 Dokument sichtbar"
                if len(docs) == 1
                else f"{len(docs)} Dokumente sichtbar"
            )
            self._set_document_state(
                f"{visible_count}. Enter öffnet die Auswahl, Shift+F10 öffnet Aktionen."
            )
        self.clear_preview()
        self._update_doc_action_controls()
        self._update_collection_export_controls()

    def add_files_dialog(self):
        """Öffnet einen Dateidialog und fügt ausgewählte Dateien dem aktuellen Thema hinzu."""
        topic = self.state_model.current_topic
        if not topic:
            messagebox.showinfo("Hinweis", "Bitte zuerst ein Thema auswählen.")
            return
        paths = filedialog.askopenfilenames(
            title="Dateien hinzufügen",
            filetypes=[("Unterstützte Dateien", "*.txt;*.doc;*.docx;*.pdf;*.odt;*.rtf;*.jpg;*.jpeg;*.gif;*.png")]
        )
        if not paths:
            return
        added = self.state_model.add_docs(topic, paths)
        _save_library_state(self)
        self._reload_docs()
        if added == 0:
            messagebox.showinfo("Hinweis", "Keine neuen unterstützten Dateien hinzugefügt.")

    def on_drop(self, event):
        """Callback für Drag-&-Drop: Fügt gedropte Dateien dem aktuellen Thema hinzu."""
        topic = self.state_model.current_topic
        if not topic:
            self._set_document_state("Wähle zuerst ein Thema, bevor du Dateien per Drag-and-drop hinzufügst.")
            return "break"
        paths = self._split_dnd_paths(event.data)
        if not paths:
            self._set_document_state("Keine gültigen Dateipfade im Drag-and-drop-Ereignis erkannt.")
            return "break"
        added = self.state_model.add_docs(topic, paths)
        _save_library_state(self)
        self._reload_docs()
        if added == 0:
            self._set_document_state("Keine neuen unterstützten Dateien per Drag-and-drop hinzugefügt.")
        return "break"

    @staticmethod
    def _split_dnd_paths(data: str):
        """Parst den Drag-&-Drop-Datenpfad (unterstützt geschweifte Klammern für Leerzeichen).

        Args:
            data: Rohstring aus dem Drop-Event (z.B. '{C:\\Pfad mit Leerzeichen\\file.pdf} /home/x.pdf')

        Returns:
            Liste von bereinigten Dateipfaden
        """
        # Formate wie {C:\Pfad mit Leerzeichen\file.pdf} /home/user/x.pdf ...
        # BUG-D4/D5-Fix: '{' nur als DnD-Trennzeichen werten, wenn cur leer ist (Tokenanfang).
        # '}' nur als Trennzeichen werten, wenn aktuell eine Klammer geöffnet ist.
        # Literal-{} in Dateinamen (z.B. "bericht{2026}.txt") werden so korrekt behandelt.
        res = []
        cur = []
        in_brace = False
        for ch in data:
            if ch == "{" and not in_brace and not cur:
                # DnD-Klammer öffnen – nur am Tokenanfang (cur leer, nicht schon in Klammer)
                in_brace = True
            elif ch == "}" and in_brace:
                # Klammer schließen
                in_brace = False
                res.append("".join(cur))
                cur = []
            elif ch == " " and not in_brace:
                if cur:
                    res.append("".join(cur))
                    cur = []
            else:
                cur.append(ch)
        if cur:
            res.append("".join(cur))
        return [p.strip() for p in res if p.strip()]

    def on_doc_right_click(self, event):
        """Zeigt das Kontextmenü beim Rechtsklick auf einen Dokumenteintrag."""
        iid = self.doc_tree.identify_row(event.y)
        if iid:
            self.doc_tree.selection_set(iid)
            self.doc_tree.focus(iid)
            self._update_doc_action_controls()
            return self.open_selected_doc_menu(event)
        return "break"

    def open_selected_doc_menu(self, event=None):
        """Öffnet Dokumentaktionen per Tastatur, Schaltfläche oder Rechtsklick."""
        sel = self.doc_tree.selection()
        if not sel:
            self._update_doc_action_controls()
            return "break"
        if event is not None and getattr(event, "x_root", 0) and getattr(event, "y_root", 0):
            x_root = event.x_root
            y_root = event.y_root
        else:
            bbox = self.doc_tree.bbox(sel[0])
            if bbox:
                x, y, width, height = bbox
                x_root = self.doc_tree.winfo_rootx() + x + max(width // 2, 16)
                y_root = self.doc_tree.winfo_rooty() + y + height
            else:
                x_root = self.doc_tree.winfo_rootx() + 16
                y_root = self.doc_tree.winfo_rooty() + 16
        self.doc_menu.tk_popup(x_root, y_root)
        return "break"

    def on_doc_double_click(self, _=None):
        """Öffnet die ausgewählte Datei im Standard-Programm des Betriebssystems."""
        sel = self.doc_tree.selection()
        if not sel:
            return
        path = sel[0]
        try:
            if platform.system() == "Windows":
                os.startfile(path)  # type: ignore
            elif platform.system() == "Darwin":
                subprocess.run(["open", path], check=False, timeout=30)
            else:
                subprocess.run(["xdg-open", path], check=False, timeout=30)
        except Exception as e:
            messagebox.showerror("Fehler", f"Konnte Datei nicht öffnen:\n{e}")

    def set_selected_read(self, is_read: bool):
        """Setzt den Gelesen-Status des ausgewählten Dokuments und aktualisiert die Ansicht.

        Args:
            is_read: True = gelesen markieren, False = Markierung entfernen
        """
        topic = self.state_model.current_topic
        sel = self.doc_tree.selection()
        if not topic or not sel:
            return
        path = sel[0]
        self.state_model.set_read(topic, path, is_read)
        _save_library_state(self)
        self._reload_docs()

    def remove_selected_doc(self):
        """Entfernt das ausgewählte Dokument aus der Bibliothek nach Bestätigung (Datei bleibt erhalten)."""
        topic = self.state_model.current_topic
        sel = self.doc_tree.selection()
        if not topic or not sel:
            return
        path = sel[0]
        if messagebox.askyesno("Entfernen", "Dokument aus der Bibliothek entfernen?\n(Originaldatei bleibt erhalten)"):
            self.state_model.remove_doc(topic, path)
            _save_library_state(self)
            self._reload_docs()

    def on_doc_select(self, _=None):
        """Callback: Dokument im Treeview ausgewählt; zeigt Vorschau oder löscht sie."""
        sel = self.doc_tree.selection()
        self._update_doc_action_controls()
        if not sel:
            self.clear_preview()
            return
        self.show_preview(sel[0])

    # Vorschau
    def clear_preview(self):
        """Leert Canvas und Textfeld der Vorschau und zeigt Platzhaltertext."""
        self._update_doc_action_controls()
        self.preview.delete("all")
        self._set_preview_text("")
        self.preview.create_text(
            14,
            14,
            anchor="nw",
            text="Keine Vorschau\nWähle ein Dokument aus der Liste.",
            fill=self._theme["muted"],
            font=("TkDefaultFont", 10),
        )
        self._set_preview_state("Keine Datei ausgewählt.")

    def show_preview(self, path: str):
        """Zeigt eine Vorschau der Datei (Bild, Text, PDF, DOCX, ODT) je nach Dateityp.

        Args:
            path: Absoluter Pfad zur anzuzeigenden Datei
        """
        self.preview.delete("all")
        self._set_preview_text("")
        ext = Path(path).suffix.lower()
        try:
            if ext in IMAGE_EXTS and PIL_AVAILABLE:
                img = Image.open(path)
                cw = self.preview.winfo_width() or 600
                ch = self.preview.winfo_height() or 320
                img.thumbnail((cw - 20, ch - 20))
                self._preview_img = ImageTk.PhotoImage(img)
                self.preview.create_image(10, 10, anchor="nw", image=self._preview_img)
                self._set_preview_text(f"Bild: {img.width}x{img.height}px\n{path}")
                self._set_preview_state(f"Bildvorschau geladen: {os.path.basename(path)}")
            elif ext in TXT_EXTS:
                content = read_text_with_fallback(path, max_chars=TXT_PREVIEW_CHARS)
                self.preview.create_text(14, 14, anchor="nw", text="Textdatei", fill=self._theme["muted"], font=("TkDefaultFont", 10))
                self._set_preview_text(content if content else "(Leer)")
                self._set_preview_state(
                    f"Textvorschau geladen: {os.path.basename(path)}"
                    if content
                    else f"Textdatei ist leer: {os.path.basename(path)}"
                )
            elif ext in PDF_EXTS and (PDF2IMG_AVAILABLE or PYMUPDF_AVAILABLE) and PIL_AVAILABLE:
                img = None
                if PDF2IMG_AVAILABLE:
                    try:
                        pages = convert_from_path(path, first_page=1, last_page=1)
                        if pages:
                            img = pages[0]
                    except Exception:
                        # pdf2image hat eigene Fehlerklassen (z. B. PDFInfoNotInstalledError ohne
                        # Poppler, unter Windows der Normalfall) — sonst liefe der PyMuPDF-Fallback nie.
                        img = None
                if img is None and PYMUPDF_AVAILABLE:
                    try:
                        doc = fitz.open(path)
                        try:
                            if len(doc) > 0:
                                page = doc[0]
                                pix = page.get_pixmap()
                                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                        finally:
                            doc.close()
                    except (OSError, ValueError, RuntimeError):
                        img = None
                if img is not None:
                    cw = self.preview.winfo_width() or 600
                    ch = self.preview.winfo_height() or 320
                    img.thumbnail((cw - 20, ch - 20))
                    self._preview_img = ImageTk.PhotoImage(img)
                    self.preview.create_image(10, 10, anchor="nw", image=self._preview_img)
                self._set_preview_text(f"PDF: {os.path.basename(path)}\n{path}")
                self._set_preview_state(f"PDF-Vorschau geladen: {os.path.basename(path)}")
            elif ext == ".docx" and DOCPREVIEW_AVAILABLE:
                try:
                    doc = docx.Document(path)
                    text = "\n".join(p.text for p in doc.paragraphs[:OFFICE_PREVIEW_PARAGRAPHS])
                    self.preview.create_text(14, 14, anchor="nw", text="DOCX-Vorschau", fill=self._theme["muted"], font=("TkDefaultFont", 10))
                    self._set_preview_text(text if text.strip() else "(Kein Textinhalt erkannt)")
                    self._set_preview_state(f"DOCX-Vorschau geladen: {os.path.basename(path)}")
                except (OSError, ValueError, KeyError) as e:
                    self._set_preview_text(f"(Keine DOCX-Vorschau möglich)\n{e}")
                    self._set_preview_state(f"DOCX-Vorschau fehlgeschlagen: {os.path.basename(path)}")
            elif ext == ".odt" and ODFPREVIEW_AVAILABLE:
                try:
                    odt_doc = odf_load(path)
                    paras = odt_doc.getElementsByType(odf_text.P)  # type: ignore
                    text_content = "\n".join(teletype.extractText(p) for p in paras[:OFFICE_PREVIEW_PARAGRAPHS])
                    self.preview.create_text(14, 14, anchor="nw", text="ODT-Vorschau", fill=self._theme["muted"], font=("TkDefaultFont", 10))
                    self._set_preview_text(text_content if text_content.strip() else "(Kein Textinhalt erkannt)")
                    self._set_preview_state(f"ODT-Vorschau geladen: {os.path.basename(path)}")
                except (OSError, ValueError, KeyError) as e:
                    self._set_preview_text(f"(Keine ODT-Vorschau möglich)\n{e}")
                    self._set_preview_state(f"ODT-Vorschau fehlgeschlagen: {os.path.basename(path)}")
            else:
                # Generische Metadaten
                try:
                    size = human_size(os.path.getsize(path))
                except OSError:
                    size = "?"
                self.preview.create_text(14, 14, anchor="nw", text="Keine Vorschau verfügbar", fill=self._theme["muted"], font=("TkDefaultFont", 10))
                self._set_preview_text(f"Datei: {os.path.basename(path)}\nTyp: {ext}\nGröße: {size}\nPfad: {path}")
                self._set_preview_state(f"Keine Vorschau verfügbar: {os.path.basename(path)}")
        except (OSError, ValueError, RuntimeError) as e:
            self.preview.create_text(14, 14, anchor="nw", text="Vorschau-Fehler", fill=self._theme["muted"], font=("TkDefaultFont", 10))
            self._set_preview_text(f"Fehler: {e}")
            self._set_preview_state(f"Vorschaufehler: {os.path.basename(path)}")

    # Export Sammel-PDF
    def create_collection_pdf(self):
        """Startet den Sammel-PDF-Export als Hintergrund-Thread (gelesene/ungelesene/alle)."""
        if self._collection_thread is not None or self._close_requested:
            return
        topic = self.state_model.current_topic
        if not topic:
            messagebox.showinfo("Hinweis", "Bitte zuerst ein Thema auswählen.")
            return
        filter_mode = self.filter_var.get()
        docs, originals = self.state_model.collection_snapshot(topic)
        worker = threading.Thread(
            target=self._create_collection_pdf_worker,
            args=(topic, filter_mode, docs, originals), daemon=False,
        )
        self._collection_thread = worker
        self._update_collection_export_controls()
        try:
            worker.start()
        except Exception as exc:
            self._collection_thread = None
            self._update_collection_export_controls()
            messagebox.showerror("Sammel-PDF nicht gestartet", str(exc), parent=self)
            return
        self.after(50, self._poll_collection_export)

    def _poll_collection_export(self):
        """Verarbeitet UI-Ergebnisse und schließt erst nach tatsächlichem Workerende."""
        worker = self._collection_thread
        if worker is None:
            return

        def drain_callbacks():
            while True:
                try:
                    callback = self._ui_callbacks.get_nowait()
                except queue.Empty:
                    break
                try:
                    callback()
                except Exception as exc:
                    self.report_callback_exception(type(exc), exc, exc.__traceback__)

        try:
            drain_callbacks()
        finally:
            if worker.is_alive():
                self.after(50, self._poll_collection_export)
            else:
                worker.join()  # Bereits beendet; kein Warten im GUI-Thread.
                try:
                    # Zwischen Empty-Prüfung und Threadende eingereihte Ergebnisse mitnehmen.
                    drain_callbacks()
                finally:
                    self._collection_thread = None
                    self.config(cursor="")
                    self._update_collection_export_controls()
                    if self._close_requested:
                        self._close_requested = False
                        self.on_close()

    def _create_collection_pdf_worker(self, topic: str, filter_mode: str,
                                      docs=None, original_paths=None):
        """Hintergrund-Worker: Konvertiert Dokumente in PDF und merged sie zu einer Datei.

        Args:
            topic: Name des Themas
            filter_mode: 'alle', 'gelesene' oder 'ungelesene'
            docs: Beim Start kopierte Dokumentdaten; None für synchronen Aufruf
            original_paths: Beim Start festgehaltene Originalpfade aller Themen
        """
        try:
            self._set_busy(True)
            if docs is None:
                docs = self.state_model.list_docs(topic)
            docs = _dedupe_topic_docs(docs)
            if filter_mode == "gelesene":
                docs = [d for d in docs if d.get("read")]
            elif filter_mode == "ungelesene":
                docs = [d for d in docs if not d.get("read")]

            if not docs:
                self.status_info("Keine passenden Dokumente für das Sammel-PDF.")
                return

            try:
                out_path = collection_output_path(
                    desktop_path(), collection_pdf_filename(topic, filter_mode),
                    (original_paths or []) + self.state_model.all_document_paths(),
                )
            except ValueError as exc:
                self.status_info(str(exc))
                return

            with tempfile.TemporaryDirectory() as tmpdir:
                tmpdir = Path(tmpdir)
                pdf_parts: list[str] = []
                skipped: list[str] = []

                for index, d in enumerate(docs):
                    src = d["path"]
                    ext = Path(src).suffix.lower()
                    try:
                        conversion_dir = tmpdir / f"document-{index}"
                        if ext not in PDF_EXTS:
                            conversion_dir.mkdir()
                        if ext in PDF_EXTS:
                            problem = pdf_part_problem(src)
                            if problem:
                                skipped.append(f"{problem}: {src}")
                            else:
                                pdf_parts.append(src)
                        elif ext in TXT_EXTS:
                            pdfp = self._txt_to_pdf(src, conversion_dir)
                            if pdfp:
                                pdf_parts.append(pdfp)
                            else:
                                skipped.append(f"TXT-Konvertierung fehlgeschlagen (ReportLab erforderlich): {src}")
                        elif ext in IMAGE_EXTS:
                            pdfp = self._image_to_pdf(src, conversion_dir)
                            if pdfp:
                                pdf_parts.append(pdfp)
                            else:
                                skipped.append(f"Bild-Konvertierung fehlgeschlagen (ReportLab/Pillow erforderlich): {src}")
                        elif ext in WORD_EXTS:
                            pdfp = self._office_to_pdf(src, conversion_dir)
                            if pdfp:
                                pdf_parts.append(pdfp)
                            else:
                                skipped.append(f"Office-Konvertierung fehlgeschlagen (Konverter fehlt, Zeitlimit erreicht oder Datei nicht lesbar): {src}")
                        else:
                            skipped.append(f"Dateityp nicht unterstützt: {src}")
                    except Exception as e:
                        skipped.append(f"Konvertierung fehlgeschlagen: {src}\n  {e}")

                details = "\n\nNicht enthalten:\n" + "\n".join(skipped) if skipped else ""

                if not pdf_parts:
                    self.status_info("Keine Dateien konnten in PDF überführt werden." + details)
                    return

                if not self._merge_pdfs(pdf_parts, out_path, original_paths=original_paths):
                    self.status_info(
                        "Konnte Sammel-PDF nicht vollständig erstellen. Prüfen Sie Quelldateien, "
                        "Schreibrechte, geschützte Originalziele und PDF-Merge-Bibliothek. "
                        "Eine vorhandene Ausgabe bleibt erhalten. Wurde das Ziel inzwischen als "
                        "Original eingebunden, starten Sie den Export erneut." + details
                    )
                    return

                if skipped:
                    summary = ("Sammel-PDF mit ausgelassenen Dokumenten erstellt:\n"
                               f"{out_path}\n\nEnthalten: {len(pdf_parts)} von {len(docs)} Dokumenten."
                               + details)
                    _post_ui(self, lambda: messagebox.showwarning("Unvollständiges Sammel-PDF", summary))
                else:
                    summary = "Sammel-PDF erstellt:\n" + str(out_path)
                    _post_ui(self, lambda: messagebox.showinfo("Erfolg", summary))
        except Exception as exc:
            error = f"Sammel-PDF konnte nicht erstellt werden:\n{exc}"
            _post_ui(self, lambda: messagebox.showerror("Sammel-PDF fehlgeschlagen", error))
        finally:
            self._set_busy(False)

    # Busy/Status
    def _set_busy(self, busy: bool):
        """Setzt den Warte-Cursor über die UI-Queue im Anwendungsthread.

        Args:
            busy: True = Warte-Cursor, False = normaler Cursor
        """
        def apply():
            self.config(cursor="watch" if busy else "")
            self.update_idletasks()
        _post_ui(self, apply)

    def status_info(self, msg: str):
        """Zeigt eine Info-Meldung thread-sicher im Hauptthread an.

        Args:
            msg: Anzuzeigende Nachricht
        """
        _post_ui(self, lambda: messagebox.showinfo("Info", msg))

    def export_library_json(self):
        """Exportiert die gesamte Bibliothek als `dokureader-library-v1.json`."""
        initialfile = f"{LIBRARY_EXPORT_SCHEMA}.json"
        out_path = filedialog.asksaveasfilename(
            title="Bibliothek als JSON exportieren",
            defaultextension=".json",
            initialdir=str(desktop_path()),
            initialfile=initialfile,
            filetypes=[("JSON-Dateien", "*.json"), ("Alle Dateien", "*.*")],
        )
        if not out_path:
            return
        try:
            protected_paths = self.state_model.all_document_paths() + [STATE_FILE]
            if self.state_model.recovery_path:
                protected_paths.append(self.state_model.recovery_path)
            if is_original_document(out_path, protected_paths):
                raise ValueError(
                    "Die gewählte Datei ist ein Original, die interne Bibliothek oder ihre Sicherung.\n"
                    "Wählen Sie eine andere JSON-Datei für den Export."
                )
            payload = build_library_export_payload(
                self.state_model.topics,
                current_topic=self.state_model.current_topic,
            )
            write_library_export(out_path, payload)
        except (OSError, ValueError, TypeError, RecursionError) as exc:
            messagebox.showerror("Fehler", f"JSON-Export fehlgeschlagen:\n{exc}")
            return
        messagebox.showinfo("Erfolg", f"Bibliothek exportiert:\n{out_path}")

    def import_library_json(self):
        """Importiert geänderte Gelesen-Markierungen aus einer `dokureader-library-v1.json`-Datei."""
        in_path = filedialog.askopenfilename(
            title="Lesestatus aus JSON importieren",
            initialdir=str(desktop_path()),
            filetypes=[("JSON-Dateien", "*.json"), ("Alle Dateien", "*.*")],
        )
        if not in_path:
            return
        try:
            payload = read_library_export(in_path)
            summary = self.state_model.reconcile_from_export(payload)
        except (OSError, ValueError, TypeError) as exc:
            messagebox.showerror("Fehler", f"JSON-Statusimport fehlgeschlagen:\n{exc}", parent=self)
            return
        self._reload_topics()
        if self.state_model.current_topic:
            self._select_topic(self.state_model.current_topic)
        else:
            self._reload_docs()
        saved = _save_library_state(self)
        if saved:
            messagebox.showinfo(
                "Status importiert",
                "Lesestatus aus Companion-JSON abgeglichen:\n"
                f"• Geändert: {summary['updated']}\n"
                f"• Unverändert: {summary['unchanged']}\n"
                f"• Übersprungen (nicht in Bibliothek): {summary['unmatched']}",
                parent=self,
            )

    # Konvertierungen
    def _txt_to_pdf(self, path: str, tmpdir: Path) -> str | None:
        """Konvertiert eine Textdatei in eine PDF via ReportLab.

        Args:
            path: Pfad zur Quelldatei (.txt)
            tmpdir: Temporäres Verzeichnis für die Ausgabe-PDF

        Returns:
            Pfad zur erstellten PDF oder None bei Fehler/fehlender Bibliothek
        """
        if not REPORTLAB_AVAILABLE:
            return None
        out = tmpdir / (Path(path).stem + "_txt.pdf")
        try:
            c = rl_canvas.Canvas(str(out), pagesize=A4)
            width, height = A4
            margin = 2 * cm
            y = height - margin
            line_height = 12
            c.setFont("Helvetica", 11)
            content = read_text_with_fallback(path)
            if content is None:
                return None
            # Umbruch nach gemessener Breite (die frühere Schätzung von 6 pt/Zeichen ließ breite
            # Zeichen über den Seitenrand laufen) und Leerzeilen als Leerzeilen erhalten.
            max_width = width - 2 * margin
            rendered: list[str] = []
            for line in content.splitlines() or [""]:
                line = line.expandtabs(4)
                if not line:
                    rendered.append("")
                while line:
                    fits, too_long = 1, len(line)
                    while fits < too_long:
                        middle = (fits + too_long + 1) // 2
                        if c.stringWidth(line[:middle], "Helvetica", 11) <= max_width:
                            fits = middle
                        else:
                            too_long = middle - 1
                    rendered.append(line[:fits])
                    line = line[fits:]
            for part in rendered:
                if part:
                    c.drawString(margin, y, part)
                y -= line_height
                if y < margin:
                    c.showPage()
                    c.setFont("Helvetica", 11)
                    y = height - margin
            c.showPage()
            c.save()
            return str(out)
        except (OSError, ValueError, RuntimeError):
            try:
                if out.exists():
                    out.unlink()
            except OSError:
                pass
            return None

    def _image_to_pdf(self, path: str, tmpdir: Path) -> str | None:
        """Konvertiert ein Bild in eine PDF (ReportLab bevorzugt, Pillow als Fallback).

        Args:
            path: Pfad zum Quellbild
            tmpdir: Temporäres Verzeichnis für die Ausgabe-PDF

        Returns:
            Pfad zur erstellten PDF oder None bei Fehler
        """
        out = tmpdir / (Path(path).stem + "_img.pdf")
        # Bevorzugt ReportLab (saubere Skalierung)
        if REPORTLAB_AVAILABLE:
            try:
                c = rl_canvas.Canvas(str(out), pagesize=A4)
                width, height = A4
                img = ImageReader(path)
                iw, ih = img.getSize()
                max_w = width - 2 * cm
                max_h = height - 2 * cm
                scale = min(max_w / iw, max_h / ih)
                w = iw * scale
                h = ih * scale
                x = (width - w) / 2
                y = (height - h) / 2
                # mask="auto": Alphakanal beachten — transparente Bereiche wurden sonst schwarz.
                c.drawImage(img, x, y, w, h, preserveAspectRatio=True, mask="auto")
                c.showPage()
                c.save()
                return str(out)
            except (OSError, ValueError, RuntimeError):
                pass
        # Fallback: Pillow direkt nach PDF
        if PIL_AVAILABLE:
            try:
                img = Image.open(path).convert("RGBA")
                background = Image.new("RGB", img.size, (255, 255, 255))
                background.paste(img, mask=img.getchannel("A"))  # Transparenz auf Weiß statt Schwarz
                background.save(out, "PDF", resolution=150.0)
                return str(out)
            except (OSError, ValueError):
                pass
        return None

    def _office_to_pdf(self, path: str, tmpdir: Path) -> str | None:
        """Konvertiert ein Office-Dokument in PDF (LibreOffice headless oder Word COM).

        Args:
            path: Pfad zum Office-Dokument (.doc, .docx, .odt, .rtf)
            tmpdir: Temporäres Verzeichnis für die Ausgabe-PDF

        Returns:
            Pfad zur erstellten PDF oder None bei Fehler/fehlenden Programmen
        """
        # Jeder Versuch verwendet neue Ausgabe- und Profilverzeichnisse.
        for candidate in ["soffice", "libreoffice"]:
            executable = shutil.which(candidate)
            if not executable:
                continue
            if platform.system() == "Windows":
                console_entry = Path(executable).with_suffix(".com")
                if console_entry.is_file():
                    executable = str(console_entry)
            staged = None
            try:
                with tempfile.TemporaryDirectory(prefix=".dokureader-libreoffice-", dir=tmpdir) as temporary:
                    work = Path(temporary).resolve()
                    output_directory = work / "output"
                    output_directory.mkdir()
                    profile = work / "profile"
                    succeeded = run_libreoffice_process(
                        [executable, "-env:UserInstallation=" + profile.as_uri(),
                         "--headless", "--norestore", "--convert-to", "pdf",
                         "--outdir", str(output_directory), str(Path(path).resolve())],
                        timeout=180,
                    )
                    output = output_directory / (Path(path).stem + ".pdf")
                    if not succeeded or not valid_pdf(output):
                        continue
                    # Vorbereitung außerhalb des Profils: dessen Bereinigung muss
                    # vor dem Ersetzen einer früheren Konvertierung gelingen.
                    descriptor, staging_path = tempfile.mkstemp(
                        prefix=".dokureader-libreoffice-result-", suffix=".tmp", dir=tmpdir,
                    )
                    staged = Path(staging_path)
                    with os.fdopen(descriptor, "wb") as destination, output.open("rb") as source:
                        shutil.copyfileobj(source, destination)
                        destination.flush()
                        os.fsync(destination.fileno())
                destination = tmpdir / (Path(path).stem + ".pdf")
                os.replace(staged, destination)
                staged = None
                return str(destination)
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
            finally:
                if staged is not None:
                    try:
                        staged.unlink(missing_ok=True)
                    except OSError:
                        pass
        # 2) Microsoft Word COM (nur Windows; öffnet DOC/DOCX/RTF; ODT oft nicht)
        if platform.system() == "Windows":
            return convert_word_to_pdf(path, tmpdir)
        return None

    def _merge_pdfs(self, pdf_paths: list[str], out_path: Path, *, original_paths=None) -> bool:
        """Führt alle PDFs vollständig zusammen und ersetzt die Ausgabe atomar.

        Args:
            pdf_paths: Liste von Pfaden zu den Einzel-PDFs
            out_path: Pfad für die zusammengeführte PDF
            original_paths: Geschützte Originalpfade aus dem Auftragssnapshot

        Returns:
            True bei Erfolg, False bei fehlendem PdfWriter oder Fehler
        """
        if not _PdfWriter:
            return False
        writer = None
        temporary_path = None
        descriptor = None
        try:
            writer = _PdfWriter()
            protected = list(pdf_paths) + list(original_paths or [])
            if not pdf_paths or is_original_document(out_path, protected):
                return False
            for p in pdf_paths:
                writer.append(p)
            if not writer.pages:
                return False
            destination = os.path.abspath(out_path)
            descriptor, temporary_path = tempfile.mkstemp(
                prefix=".dokureader-pdf-", suffix=".tmp",
                dir=os.path.dirname(destination),
            )
            stream = os.fdopen(descriptor, "wb")
            descriptor = None
            with stream as f:
                writer.write(f)
                f.flush()
                os.fsync(f.fileno())
            # Auch unter Windows müssen die Quelldateien vor dem Ersetzen frei sein.
            writer.close()
            writer = None
            state = getattr(self, "state_model", None)
            if isinstance(state, State):
                return state.publish_collection_pdf(temporary_path, destination, protected)
            if is_original_document(destination, protected):
                return False
            os.replace(temporary_path, destination)
            return True
        except Exception:
            # Die optionalen PDF-Backends haben eigene Fehlerklassen. Ein Fehler
            # darf weder eine Teilausgabe veröffentlichen noch den Worker abbrechen.
            return False
        finally:
            if writer is not None:
                try:
                    writer.close()
                except Exception:
                    pass
            if descriptor is not None:
                os.close(descriptor)
            if temporary_path is not None:
                try:
                    os.unlink(temporary_path)
                except OSError:
                    pass

    def save_library(self, _event=None):
        """Save all current edits, including a retry after failed automatic saving."""
        _save_library_state(self, retry_recovery=True)
        return "break"

    def on_close(self):
        """Callback beim Schließen des Fensters: State speichern und App beenden."""
        if getattr(self, "_collection_thread", None) is not None:
            self._close_requested = True
            self._update_collection_export_controls()
            return
        if not _save_library_state(self):
            return
        self.destroy()


if __name__ == "__main__":
    app = App()
    app.mainloop()

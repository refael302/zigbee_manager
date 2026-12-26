"""Integration version and changelog (SSOT: manifest.json + changelog.json)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

_DIR = Path(__file__).resolve().parent
_MANIFEST_PATH = _DIR / "manifest.json"
_CHANGELOG_PATH = _DIR / "changelog.json"

_SEMVER_PARTS = 3


def manifest_version() -> str:
    """Return the installed integration version from manifest.json."""
    try:
        data = json.loads(_MANIFEST_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return "0.0.0"
    version = str(data.get("version") or "").strip()
    return version or "0.0.0"


def load_changelog() -> dict[str, dict[str, Any]]:
    """Return the full changelog keyed by version (newest entries first in file order)."""
    try:
        raw = json.loads(_CHANGELOG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(raw, dict):
        return {}
    result: dict[str, dict[str, Any]] = {}
    for version, entry in raw.items():
        if isinstance(version, str) and isinstance(entry, dict):
            result[version] = entry
    return result


def is_semver(version: str) -> bool:
    """True when version is MAJOR.MINOR.PATCH with numeric parts."""
    parts = version.split(".")
    if len(parts) != _SEMVER_PARTS:
        return False
    return all(part.isdigit() for part in parts)


def _changes_for(entry: dict[str, Any], language: str | None) -> list[str]:
    lang = (language or "en").lower()
    key = "changes_he" if lang.startswith("he") or lang == "iw" else "changes_en"
    changes = entry.get(key) or entry.get("changes_en") or entry.get("changes_he") or []
    if not isinstance(changes, list):
        return []
    return [str(item) for item in changes if str(item).strip()]


def version_notes(version: str | None = None, language: str | None = None) -> dict[str, Any]:
    """Return date + localized change list for one version (default: installed)."""
    ver = version or manifest_version()
    entry = load_changelog().get(ver) or {}
    return {
        "version": ver,
        "date": entry.get("date"),
        "changes": _changes_for(entry, language),
    }


def changelog_history(language: str | None = None) -> list[dict[str, Any]]:
    """Return every changelog entry, newest version first."""
    items = [
        version_notes(version, language) for version in load_changelog()
    ]
    items.sort(key=lambda item: _semver_key(str(item["version"])), reverse=True)
    return items


def _semver_key(version: str) -> tuple[int, int, int]:
    parts = version.split(".")
    nums = [int(part) if part.isdigit() else 0 for part in parts[:_SEMVER_PARTS]]
    while len(nums) < _SEMVER_PARTS:
        nums.append(0)
    return nums[0], nums[1], nums[2]


def release_notes_markdown(version: str) -> str:
    """Bilingual GitHub Release body for one version, from changelog.json."""
    notes_he = version_notes(version, "he")
    notes_en = version_notes(version, "en")
    lines = [f"## Zigbee Manager v{version}", ""]
    date = notes_en.get("date") or notes_he.get("date")
    if date:
        lines.extend([f"**Date:** {date}", ""])
    lines.append("### מה השתנה")
    changes_he = notes_he["changes"] or ["אין פירוט שינויים לגרסה זו."]
    lines.extend(f"- {item}" for item in changes_he)
    lines.extend(["", "### What changed"])
    changes_en = notes_en["changes"] or ["No change notes for this version."]
    lines.extend(f"- {item}" for item in changes_en)
    lines.extend(["", "HACS: install/update from this published release."])
    return "\n".join(lines) + "\n"

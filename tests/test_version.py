"""Tests for integration version and changelog SSOT."""

from __future__ import annotations

import json
from pathlib import Path

from zigbee_manager.version import (
    changelog_history,
    is_semver,
    load_changelog,
    manifest_version,
    release_notes_markdown,
    version_notes,
)

_ROOT = Path(__file__).resolve().parents[1]
_MANIFEST = _ROOT / "custom_components" / "zigbee_manager" / "manifest.json"
_CHANGELOG = _ROOT / "custom_components" / "zigbee_manager" / "changelog.json"


def test_manifest_version_is_semver():
    version = manifest_version()
    assert is_semver(version)
    assert version == json.loads(_MANIFEST.read_text(encoding="utf-8"))["version"]


def test_changelog_covers_installed_version():
    version = manifest_version()
    changelog = load_changelog()
    assert version in changelog
    notes = version_notes(version, "he")
    assert notes["changes"]
    assert version_notes(version, "en")["changes"]


def test_every_changelog_entry_has_bilingual_changes():
    changelog = json.loads(_CHANGELOG.read_text(encoding="utf-8"))
    assert changelog
    for version, entry in changelog.items():
        assert is_semver(version), version
        assert entry.get("date")
        assert entry.get("changes_he")
        assert entry.get("changes_en")


def test_changelog_history_newest_first():
    history = changelog_history("en")
    versions = [item["version"] for item in history]
    assert versions[0] == manifest_version()
    assert versions == sorted(versions, key=lambda v: tuple(int(p) for p in v.split(".")), reverse=True)


def test_release_notes_include_what_changed():
    version = manifest_version()
    body = release_notes_markdown(version)
    assert f"v{version}" in body
    assert "מה השתנה" in body
    assert "What changed" in body
    for item in version_notes(version, "en")["changes"]:
        assert item in body

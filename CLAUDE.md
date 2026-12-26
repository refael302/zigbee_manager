# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

`zigbee_manager` is a Home Assistant custom integration (HACS-installable, `hacs.json`) that monitors a Zigbee2MQTT (Z2M) network over MQTT and sends Hebrew Telegram alerts (device joined/removed/unavailable/silent, bridge down/up, network stale, Z2M-vs-HA mismatch). It is a monitoring layer only — it creates sensors and one button, not device entities. User-facing docs are in `README.md`; release version lives in `custom_components/zigbee_manager/manifest.json`; what changed in each version lives in `custom_components/zigbee_manager/changelog.json`.

## Commands

```bash
pip install -r requirements-dev.txt   # only pytest; homeassistant is NOT installed
pytest                                # all tests (config in pyproject.toml, -q)
pytest tests/test_alert_engine.py     # one file
pytest tests/test_alert_engine.py -k name   # one test
```

CI (`.github/workflows/tests.yml`) runs pytest on Python 3.12 and 3.13. There is no linter or build step. Runtime can only be verified inside a real Home Assistant instance (copy `custom_components/zigbee_manager/` into its `config/custom_components/`).

## Architecture

Data flow: Z2M MQTT topics → `mqtt_bridge.py` (subscribes to `bridge/state|devices|event|info`, per-device availability and state messages; decodes payloads) → `ZigbeeManagerCoordinator` handlers (`async_handle_*` in `coordinator.py`, the hub of the integration) → entities in `entities/` (`sensor.py`/`button.py` at the package root are thin platform shims) and alerts.

Alert pipeline (all in/around `coordinator.py`): events go through `_emit` → `AlertEngine.plan_telegram` (`alert_engine.py`, pure logic) which decides send-now / queue-for-digest / suppress (`TelegramAction`, `SuppressReason`). Rules: 1-minute startup grace then one startup summary; `GlobalSendGate` allows one digest message per 5 minutes; bridge offline/online and network-stale alerts are critical and sent immediately; during a "bridge incident" per-device alerts are only logged. `notifier.py` delivers via HA's `telegram_bot` service; `alert_format.py` builds the Hebrew message text.

HA side: `ha_bridge.py` builds a lookup of MQTT devices/entities from HA registries (matching by IEEE, friendly name, `zigbee2mqtt` identifiers, entity unique_id) and `HaStateTracker` listens to entity state changes; `ha_status.py` holds the pure status/mismatch logic. `device_registry.py` is the in-memory `DeviceState` model; `device_snapshot.py` / `device_snapshot_store.py` persist the last-known device baseline to disk for startup "vanished device" alerts (once per device per day; reset via the button). `system_status.py` computes the overall health sensor; `integration_log.py` keeps the recent alert history (50 records). Config/options UI is `config_flow.py`; all keys/defaults are in `const.py`. Strings: `strings.json` + `translations/{en,he}.json`.

Setup/unload wiring is in `__init__.py` (coordinator + MQTT subscriptions stored in `hass.data[DOMAIN][entry_id]`; options changes reload the entry).

## Testing convention

Tests only cover the pure modules (alert engine, registry, snapshot, ha_status, notifier, system_status, etc.). `tests/conftest.py` registers the `zigbee_manager` package manually via `importlib` so that `__init__.py` (which imports `homeassistant`) is never loaded. Consequently, new logic that should be unit-testable must live in modules that do not import `homeassistant` at module level (or tests must stub it).

## Repo conventions

- `.cursor/rules/auto-git-commit.mdc` expects: after code changes, review `git status/diff`, stage only relevant files (never secrets, `*.log`, `ops_*.txt`, `.pytest_cache/`), commit with a concise 1–2 sentence "why" message, and `git push origin main` — unless the task was read-only or the user said not to. Use PowerShell-compatible commands (no bash heredocs).
- `.cursor/rules/version-update-sync.mdc`: every user-facing change bumps `manifest.json`, adds a bilingual `changelog.json` entry, and after the version is on `main` a published GitHub Release `vX.Y.Z` is required so HACS shows the version number. `.github/workflows/release.yml` creates that release from `changelog.json` when `main` changes version files.
- Installed version is shown in HA on the device (`sw_version`) and `sensor.*_version` (changes + history from `changelog.json`). Read the version only via `version.py`.
- `push_to_github.bat` / `pull_from_github.bat` / `commit-msg.ps1` are interactive Windows helpers; don't invoke them from automation.
- User-facing alert text is Hebrew; keep new alert messages consistent with `alert_format.py`.

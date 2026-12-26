"""Shared Home Assistant device info for Zigbee Manager entities."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.entity import DeviceInfo

from .const import DOMAIN, NAME
from .version import manifest_version


def integration_device_info(entry: ConfigEntry) -> DeviceInfo:
    """Device registry payload, including the installed integration version."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title or NAME,
        manufacturer=NAME,
        sw_version=manifest_version(),
    )

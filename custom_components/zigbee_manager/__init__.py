"""Zigbee Manager: monitoring and alerting layer for a Zigbee2MQTT network."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import CONF_BASE_TOPIC, DEFAULT_BASE_TOPIC, DOMAIN, NAME, PLATFORMS
from .coordinator import ZigbeeManagerCoordinator
from .mqtt_bridge import async_subscribe_z2m
from .version import manifest_version

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Zigbee Manager from a config entry."""
    version = manifest_version()
    _LOGGER.info("Setting up Zigbee Manager %s", version)
    device_registry = dr.async_get(hass)
    device = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title or NAME,
        manufacturer=NAME,
        sw_version=version,
    )
    device_registry.async_update_device(
        device.id,
        name=entry.title or NAME,
        manufacturer=NAME,
        sw_version=version,
    )

    coordinator = ZigbeeManagerCoordinator(hass, entry)
    await coordinator.async_load_device_snapshot()

    base_topic = entry.data.get(CONF_BASE_TOPIC, DEFAULT_BASE_TOPIC)
    unsubs = await async_subscribe_z2m(hass, coordinator, base_topic)

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator,
        "unsubs": unsubs,
    }

    await coordinator.async_config_entry_first_refresh()
    coordinator.async_schedule_startup_finalizer()
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload the entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id, None)
        if data:
            coordinator: ZigbeeManagerCoordinator = data["coordinator"]
            await coordinator.async_shutdown()
            coordinator.async_shutdown_ha_tracker()
            for unsub in data["unsubs"]:
                unsub()
    return unload_ok

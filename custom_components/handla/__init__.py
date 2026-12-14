"""Register Handla's bundled dashboard card and manage one platform per list."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.helpers.storage import Store

DOMAIN = "handla"
PLATFORMS = [Platform.TODO]


async def async_setup(hass, config):
    """Expose the versioned static module once for all configuration entries."""
    url = "/handla/handla-card.js"
    await hass.http.async_register_static_paths(
        [StaticPathConfig(url, str(Path(__file__).with_name("handla-card.js")), False)]
    )
    add_extra_js_url(hass, url + "?v=1.0.0")
    return True


async def async_setup_entry(hass, entry):
    """Start the shared list associated with this entry."""
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    """Unload this list without discarding its contents."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass, entry):
    """Drop private list storage when the user removes its configuration."""
    await Store(hass, 1, f"{DOMAIN}.{entry.entry_id}").async_remove()

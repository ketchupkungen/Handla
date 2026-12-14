"""Register Handla's bundled dashboard card and manage one platform per list."""

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.const import Platform
from homeassistant.helpers import service
from homeassistant.helpers.storage import Store

from .groceries import load_catalog

DOMAIN = "handla"
PLATFORMS = [Platform.TODO]


async def async_setup(hass, config):
    """Expose the versioned static module once for all configuration entries."""
    await hass.async_add_executor_job(load_catalog)
    url = "/handla/handla-card.js"
    await hass.http.async_register_static_paths(
        [
            StaticPathConfig(
                "/handla/" + name, str(Path(__file__).with_name(name)), False
            )
            for name in ("handla-card.js", "names.json", "foods.json")
        ]
    )
    add_extra_js_url(hass, url + "?v=1.1.0")
    if hasattr(service, "async_register_platform_entity_service"):
        service.async_register_platform_entity_service(
            hass,
            DOMAIN,
            "manage_category",
            entity_domain="todo",
            schema=CATEGORY_SCHEMA,
            func="async_manage_category",
        )
    return True


CATEGORY_SCHEMA = {"operation": str, "category_id": str, "title": str, "icon": str}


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
    await Store(hass, 1, f"{DOMAIN}.preferences.{entry.entry_id}").async_remove()

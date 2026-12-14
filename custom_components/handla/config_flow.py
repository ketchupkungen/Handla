"""Create independently named household lists from Settings."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow

from . import DOMAIN


class HandlaFlow(ConfigFlow, domain=DOMAIN):
    """Configure one shared list with a case-insensitive unique name."""

    async def async_step_user(self, user_input=None):
        """Validate the display name and reject duplicate entries."""
        errors = {}
        if user_input is not None:
            name = user_input["name"].strip()
            if 1 <= len(name) <= 64:
                await self.async_set_unique_id(name.casefold())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=name, data={"name": name})
            errors["base"] = "invalid_name"
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({vol.Required("name"): str}),
            errors=errors,
        )

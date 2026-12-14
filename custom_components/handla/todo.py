"""Persist shared lists and publish category hints through native to-do descriptions."""

import re
from dataclasses import replace
from uuid import uuid4

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import entity_platform, service
from homeassistant.helpers.storage import Store

from . import CATEGORY_SCHEMA, DOMAIN
from .groceries import CATEGORIES, classify, product_key

TAG = re.compile(r"^\[handla:(auto|fixed|learned|forget):([a-z0-9]+)\]\n?")


def categorized(item, prefs):
    """Refresh automatic tags on rename and keep explicit categories and user notes."""
    title = (item.summary or "").strip()
    if not title:
        raise ServiceValidationError(translation_domain=DOMAIN, translation_key="empty")
    notes = item.description or ""
    tag = TAG.match(notes)
    fixed = (
        tag
        and tag[1] == "fixed"
        and (tag[2] in CATEGORIES or tag[2] in prefs["groups"])
    )
    learned = prefs["learned"].get(product_key(title))
    category = tag[2] if fixed else learned or classify(title)
    mode = "fixed" if fixed else "learned" if learned else "auto"
    header = f"[handla:{mode}:{category}]"
    notes = TAG.sub("", notes, count=1)
    return replace(
        item, summary=title, description=header + ("\n" + notes if notes else "")
    )


async def async_setup_entry(hass, entry, async_add_entities):
    """Restore a single list before exposing it to clients."""
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
    if not hasattr(service, "async_register_platform_entity_service"):
        entity_platform.async_get_current_platform().async_register_entity_service(
            "manage_category", CATEGORY_SCHEMA, "async_manage_category"
        )
    settings = Store(hass, 1, f"{DOMAIN}.preferences.{entry.entry_id}")
    prefs = await settings.async_load()
    rows = await store.async_load() or []
    if prefs is None:
        prefs = {"groups": {}, "learned": {}}
        for row in rows:
            tag = TAG.match(row.get("description") or "")
            if tag and tag[1] == "fixed" and tag[2] in CATEGORIES:
                prefs["learned"][product_key(row["summary"])] = tag[2]
        await settings.async_save(prefs)
    items = [
        categorized(TodoItem(**{**row, "status": TodoItemStatus(row["status"])}), prefs)
        for row in rows
    ]
    async_add_entities([HandlaList(entry, store, items, settings, prefs)])


class HandlaList(TodoListEntity):
    """Keep immutable snapshots so simultaneous additions never replace each other."""

    _attr_should_poll = False
    _attr_icon = "mdi:basket-outline"
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.DELETE_TODO_ITEM
        | TodoListEntityFeature.SET_DESCRIPTION_ON_ITEM
    )

    def __init__(self, entry, store, items, settings, prefs):
        """Bind the entity to a stable config entry and its restored items."""
        self._attr_unique_id = entry.entry_id
        self._attr_name = entry.data["name"]
        self._store = store
        self._settings = settings
        self._prefs = prefs
        self._attr_todo_items = items
        self._revision = uuid4().hex

    @property
    def extra_state_attributes(self):
        """Signal even count-preserving edits without recording product names."""
        return {
            "handla_revision": self._revision,
            "handla_categories": dict(self._prefs["groups"]),
        }

    def _preference_snapshot(self):
        """Return a detached snapshot so queued disk writes cannot see later edits."""
        return {key: dict(values) for key, values in self._prefs.items()}

    def _save_preferences(self):
        """Queue private list preferences independently of the 1.0 item format."""
        self._settings.async_delay_save(self._preference_snapshot, 0.5)

    async def async_manage_category(
        self, operation="", category_id="", title="", icon=""
    ):
        """Create, edit or remove a list category without deleting any groceries."""
        groups = self._prefs["groups"]
        title = title.strip()
        icon = icon.strip()
        if operation == "create":
            category_id = "c" + uuid4().hex
            if len(groups) >= 64:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="limit"
                )
        elif category_id not in groups or operation not in {"edit", "remove"}:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="missing_category"
            )
        if operation == "remove":
            del groups[category_id]
            self._prefs["learned"] = {
                k: v for k, v in self._prefs["learned"].items() if v != category_id
            }
        else:
            if (
                not title
                or len(title) > 40
                or not icon
                or len(icon) > 12
                or any(
                    g["title"].casefold() == title.casefold()
                    for k, g in groups.items()
                    if k != category_id
                )
            ):
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="invalid_category"
                )
            groups[category_id] = {"title": title, "icon": icon}
        self._save_preferences()
        self._publish([categorized(i, self._prefs) for i in self.todo_items])

    def _snapshot(self):
        """Serialize supported native fields into version-one storage rows."""
        return [
            {
                "uid": i.uid,
                "summary": i.summary,
                "status": TodoItemStatus(i.status).value,
                "description": i.description,
            }
            for i in self.todo_items
        ]

    def _publish(self, items):
        """Commit synchronously on the event loop and coalesce rapid disk writes."""
        self._attr_todo_items = items
        self._revision = uuid4().hex
        self._store.async_delay_save(self._snapshot, 0.5)
        self.async_write_ha_state()

    async def async_will_remove_from_hass(self):
        """Flush pending edits before a config entry reload."""
        await self._store.async_save(self._snapshot())
        await self._settings.async_save(self._preference_snapshot())
        await super().async_will_remove_from_hass()

    async def async_create_todo_item(self, item):
        """Append a new grocery with its own immutable identifier."""
        new = replace(item, uid=uuid4().hex, status=TodoItemStatus.NEEDS_ACTION)
        self._publish([*self.todo_items, categorized(new, self._prefs)])

    async def async_update_todo_item(self, item):
        """Replace one native item by UID, rejecting a stale edit after removal."""
        old = next((i for i in self.todo_items if i.uid == item.uid), None)
        if not old:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="missing_item"
            )
        key = product_key(item.summary or "")
        tag = TAG.match(item.description or "")
        if not (item.summary or "").strip():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="empty"
            )
        if (
            key
            and tag
            and tag[1] == "fixed"
            and (item.description != old.description or item.summary != old.summary)
        ):
            if tag[2] not in CATEGORIES and tag[2] not in self._prefs["groups"]:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key="missing_category"
                )
            self._prefs["learned"][key] = tag[2]
            self._save_preferences()
        elif key and tag and tag[1] == "forget":
            self._prefs["learned"].pop(key, None)
            self._save_preferences()
        self._publish(
            [
                categorized(item if i.uid == item.uid else i, self._prefs)
                for i in self.todo_items
            ]
        )

    async def async_delete_todo_items(self, uids):
        """Remove only the specified UIDs, including native clear-completed requests."""
        removed = set(uids)
        self._publish([i for i in self.todo_items if i.uid not in removed])

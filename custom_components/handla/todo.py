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
from homeassistant.helpers.storage import Store

from . import DOMAIN
from .groceries import CATEGORIES, classify

TAG = re.compile(r"^\[handla:(auto|fixed):([a-z]+)\]\n?")


def categorized(item):
    """Refresh automatic tags on rename and keep explicit categories and user notes."""
    title = (item.summary or "").strip()
    if not title:
        raise ServiceValidationError("Enter a product name.")
    notes = item.description or ""
    tag = TAG.match(notes)
    fixed = tag and tag[1] == "fixed" and tag[2] in CATEGORIES
    category = tag[2] if fixed else classify(title)
    header = f"[handla:{'fixed' if fixed else 'auto'}:{category}]"
    notes = TAG.sub("", notes, count=1)
    return replace(
        item, summary=title, description=header + ("\n" + notes if notes else "")
    )


async def async_setup_entry(hass, entry, async_add_entities):
    """Restore a single list before exposing it to clients."""
    store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
    rows = await store.async_load() or []
    items = [
        categorized(TodoItem(**{**row, "status": TodoItemStatus(row["status"])}))
        for row in rows
    ]
    async_add_entities([HandlaList(entry, store, items)])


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

    def __init__(self, entry, store, items):
        """Bind the entity to a stable config entry and its restored items."""
        self._attr_unique_id = entry.entry_id
        self._attr_name = entry.data["name"]
        self._store = store
        self._attr_todo_items = items
        self._revision = uuid4().hex

    @property
    def extra_state_attributes(self):
        """Signal even count-preserving edits without recording product names."""
        return {"handla_revision": self._revision}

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
        await super().async_will_remove_from_hass()

    async def async_create_todo_item(self, item):
        """Append a new grocery with its own immutable identifier."""
        new = replace(item, uid=uuid4().hex, status=TodoItemStatus.NEEDS_ACTION)
        self._publish([*self.todo_items, categorized(new)])

    async def async_update_todo_item(self, item):
        """Replace one native item by UID, rejecting a stale edit after removal."""
        if not any(i.uid == item.uid for i in self.todo_items):
            raise ServiceValidationError("Item no longer exists.")
        self._publish(
            [categorized(item) if i.uid == item.uid else i for i in self.todo_items]
        )

    async def async_delete_todo_items(self, uids):
        """Remove only the specified UIDs, including native clear-completed requests."""
        removed = set(uids)
        self._publish([i for i in self.todo_items if i.uid not in removed])

"""Exercise Handla with real Core native service handlers and a temporary Store."""

import asyncio
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from homeassistant.components import frontend
from homeassistant.components.todo import services
from homeassistant.const import __version__
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import DATA_DOMAIN_PLATFORM_ENTITIES
from homeassistant.helpers.storage import Store

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.handla import async_remove_entry, config_flow, todo


async def run(folder):
    """Check service compatibility, concurrent adds, list isolation and reload."""
    hass = HomeAssistant(folder)
    from custom_components.handla import async_setup

    hass.http = SimpleNamespace(async_register_static_paths=AsyncMock())
    urls = hass.data[frontend.DATA_EXTRA_MODULE_URL] = frontend.UrlManager(Mock(), [])
    assert await async_setup(hass, {})
    route = hass.http.async_register_static_paths.call_args.args[0][0]
    assert Path(route.path).is_file()
    assert route.url_path + "?v=1.1.0" in urls.urls
    assert hass.services.has_service("handla", "manage_category")
    schema = hass.services.async_services()["handla"]["manage_category"].schema
    assert (
        schema(
            {
                "entity_id": "todo.test",
                "operation": "create",
                "category_id": "",
                "title": "Garden",
                "icon": "🌱",
            }
        )["title"]
        == "Garden"
    )
    flow = config_flow.HandlaFlow()
    flow.hass = hass
    form = await flow.async_step_user()
    assert form["data_schema"]({"name": "Mat"}) == {"name": "Mat"}
    entry = SimpleNamespace(entry_id="test", data={"name": "Mat"})
    entities = []
    await todo.async_setup_entry(hass, entry, entities.extend)
    entity = entities[0]
    entity.hass = hass
    entity.async_write_ha_state = Mock()
    assert entity.state == 0
    await asyncio.gather(
        *(
            services._async_add_todo_item(entity, SimpleNamespace(data={"item": s}))
            for s in ["Mjölk 2L", "3 apples", "Ice cream"]
        )
    )
    assert entity.state == 3
    a, b, c = entity.todo_items
    assert [i.description for i in (a, b, c)] == [
        "[handla:auto:dairy]",
        "[handla:auto:produce]",
        "[handla:auto:frozen]",
    ]
    for change in [
        {"item": a.uid, "status": "completed"},
        {"item": b.uid, "rename": "Bröd"},
        {"item": c.uid, "description": "[handla:fixed:snacks]\nNote"},
    ]:
        await services._async_update_todo_item(entity, SimpleNamespace(data=change))
    assert entity.state == 2
    assert entity.todo_items[1].description == "[handla:auto:bakery]"
    assert entity.todo_items[2].description.endswith("snacks]\nNote")
    await entity.async_will_remove_from_hass()
    await todo.async_setup_entry(hass, entry, entities.extend)
    restored = entities[-1]
    assert restored.todo_items == entity.todo_items
    restored.async_write_ha_state = Mock()
    await restored.async_delete_todo_items([a.uid, b.uid])
    assert restored.state == 1
    await restored.async_will_remove_from_hass()
    await todo.async_setup_entry(
        hass, SimpleNamespace(entry_id="other", data={"name": "Other"}), entities.extend
    )
    assert entities[-1].state == 0
    legacy = SimpleNamespace(entry_id="legacy", data={"name": "Legacy"})
    await Store(hass, 1, "handla.legacy").async_save(
        [
            {
                "uid": "v1",
                "summary": "2 L mjölk",
                "description": "[handla:fixed:pantry]\nOriginal note",
                "status": "completed",
            },
            {
                "uid": "v2",
                "summary": "bannaner",
                "description": "[handla:auto:other]",
                "status": "needs_action",
            },
        ]
    )
    await todo.async_setup_entry(hass, legacy, entities.extend)
    test = entities[-1]
    test.entity_id = "todo.legacy"
    test.hass = hass
    test.async_write_ha_state = Mock()
    assert test.state == 1 and test.todo_items[0].description.endswith("Original note")
    assert test.todo_items[1].description == "[handla:auto:produce]"
    await test.async_create_todo_item(todo.TodoItem(summary="Mjölk 5L"))
    assert test.todo_items[-1].description == "[handla:learned:pantry]"
    hass.data[DATA_DOMAIN_PLATFORM_ENTITIES] = {
        ("todo", "handla"): {test.entity_id: test}
    }
    await hass.services.async_call(
        "handla",
        "manage_category",
        {
            "entity_id": test.entity_id,
            "operation": "create",
            "title": "Garden",
            "icon": "🌱",
            "category_id": "",
        },
        blocking=True,
    )
    custom = next(iter(test.extra_state_attributes["handla_categories"]))
    try:
        await test.async_manage_category("create", "", "garden", "🎍")
    except ServiceValidationError:
        pass
    else:
        raise AssertionError("Duplicate category accepted")
    await test.async_manage_category("edit", custom, "Market", "🛍️")
    await services._async_update_todo_item(
        test,
        SimpleNamespace(
            data={
                "item": "v2",
                "description": f"[handla:fixed:{custom}]\nKeep this note",
            }
        ),
    )
    await test.async_will_remove_from_hass()
    await todo.async_setup_entry(hass, legacy, entities.extend)
    newer = entities[-1]
    newer.async_write_ha_state = Mock()
    assert (
        newer.extra_state_attributes["handla_categories"][custom]["title"] == "Market"
    )
    await newer.async_create_todo_item(todo.TodoItem(summary="5 bannaner"))
    assert newer.todo_items[-1].description == f"[handla:learned:{custom}]"
    await newer.async_manage_category("remove", custom)
    assert newer.todo_items[1].description == "[handla:auto:produce]\nKeep this note"
    assert newer.todo_items[-1].description == "[handla:auto:produce]"
    await services._async_update_todo_item(
        newer,
        SimpleNamespace(
            data={"item": "v1", "description": "[handla:forget:other]\nOriginal note"}
        ),
    )
    await newer.async_create_todo_item(todo.TodoItem(summary="Mjölk"))
    assert newer.todo_items[-1].description == "[handla:auto:dairy]"
    assert newer.todo_items[0].status == "completed"
    await newer.async_will_remove_from_hass()
    await async_remove_entry(hass, legacy)
    assert await Store(hass, 1, "handla.preferences.legacy").async_load() is None
    await async_remove_entry(hass, entry)
    await todo.async_setup_entry(hass, entry, entities.extend)
    assert entities[-1].state == 0
    await hass.async_block_till_done()
    print("Core", __version__, "passed")


with tempfile.TemporaryDirectory() as folder:
    asyncio.run(run(folder))

# Handla

**Smart grocery lists for Home Assistant, available in English and Swedish.**

Handla groups groceries into shopping categories as you type them into a shared list. Each list is a native Home Assistant to-do entity. The dashboard card follows your Home Assistant language and recognizes grocery names in both languages on the same list. No external service processes your groceries.

## Upgrade from 1.0

1. Back up Home Assistant. Open **Settings → System → Updates** and select **Handla**. If the release is missing, open Handla in Marketplace and refresh its information.
2. Install **v1.1.0** and restart Home Assistant when prompted.
3. Reopen your existing dashboard. If the **Categories** button is missing, refresh the page or reopen the Companion app.

Keep the existing Handla integration entry. Removing it deletes its list. Your list ID, items, completion status, notes and dashboard configuration stay in place during an upgrade. Items using automatic categories may move as the dictionary improves. Existing manual choices become list preferences.

## First installation

In **Settings → Marketplace**, choose **Add from link**. Connect GitHub if prompted. Add `https://github.com/ketchupkungen/Handla`, select **Integration** if asked, then install the latest stable version. Restart Home Assistant when prompted.

For older installations with HACS, use **Custom repositories**, add the same URL with type **Integration**, download Handla and restart. For a manual installation, extract the release source and copy `custom_components/handla` into `/config/custom_components/` before restarting. Manual copies do not track releases on their own.

1. Go to **Settings → Devices & services → Add integration → Handla** and name your list. Repeat to create separate lists.
2. Edit your dashboard and choose **Add card → Handla**. Check the selected entity if you have several lists.
3. To configure the card manually, use your own list ID in the following YAML.

```yaml
type: custom:handla-card
entity: todo.handla
```

The optional `title` field changes the card heading. The card uses the active Home Assistant interface language, with the system language as a fallback. Unsupported languages fall back to English. The old `language` card setting is ignored. Product names and custom category labels keep the spelling you entered.

## Shopping

- Type at least two characters to see up to five suggestions. List items have priority over catalog suggestions. Tap a suggestion or choose it with the arrow keys and press Enter. Press **+** or Enter to add the item. A quantity such as **2 L** stays with the name.
- Tap an item to mark it as purchased. Open **Purchased** and tap the item again to undo.
- Choose **•••** to edit an item or correct its category. Handla remembers the choice on this list, even after you remove the product. **Milk 2 L** and **1 L milk** share a preference. Select **Automatic** to forget the choice. Other explicitly assigned items keep their own category.
- Open **Categories** to create a category with a name and an icon. Select an existing custom category to rename it, change its icon or remove it. Removing a category returns its items to automatic sorting. Each list supports up to 64 custom categories.

## How matching works

The local catalog contains over 6,000 distinct normalized names and phrases. These include translations, aliases and prepared dishes. The count does not represent distinct retail products. Suggestions use short names in your interface language. Both languages remain active for classification.

The classifier checks saved choices and exact product names, recognizes frozen items and prefers longer phrases over single words. For example, **tomatoes** go under Fruit & vegetables, **chopped tomatoes** under Pantry and **frozen tomatoes** under Frozen. It also checks common Swedish compound endings, recognizes brands such as Arla, Bregott, Oatly and Felix, and tolerates a single missing, extra, substituted or transposed letter in many words of five or more characters. A specific product generally takes priority over a brand. Unknown items go under **Other**. You can correct an incorrect match at any time.

## Automations and storage

Use native to-do actions to update a list from Home Assistant.

```yaml
action: todo.add_item
target:
  entity_id: todo.handla
data:
  item: "Milk 2 L"
```

The first description line stores a category marker such as `[handla:auto:dairy]`. Native clients may display it. Notes below the marker are preserved. The `handla.manage_category` action targets Handla entities. The `handla_categories` attribute contains the custom category IDs, names and icons.

Shopping requires a connection to Home Assistant. Simultaneous edits to the same item can overwrite each other. The integration stores list items and preferences separately in Home Assistant storage. Removing the integration entry deletes both. For rollback, restore the pre-upgrade backup. For test commands and compatibility notes, see the [change history](CHANGELOG.md).

## Data credits

Food names are adapted from [Livsmedelsverket, the Swedish Food Agency](https://www.livsmedelsverket.se/om-oss/psidata/livsmedelsdatabasen) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Handla pairs the Swedish and English records, normalizes whitespace and adds its own shopping categories, aliases and matching rules. The agency does not endorse Handla. See [data sources](custom_components/handla/DATA.md).

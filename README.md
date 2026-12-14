# Handla 1.0.0

A local grocery list integration and dashboard card for Home Assistant. Each entry creates a new native to-do list. People with access to that list can shop together. Existing shopping lists are left alone.

## Install and update through Marketplace or HACS

On current Home Assistant versions, open **Settings → Marketplace → Add from link**. Connect GitHub if prompted. Enter `https://github.com/ketchupkungen/Handla`, select **Integration** if prompted and install the latest stable release. Restart Home Assistant when prompted.

On older installations with HACS, open **HACS → Custom repositories**, add the same URL with type **Integration**, and download Handla. Restart Home Assistant.

For a first installation, follow steps 2–4 below. If you already have a manual copy, back up your configuration first and keep the existing Handla configuration entry and dashboard. **Removing the entry deletes its list.** Install over the matching files only if you have no custom edits. After restart, check the installed version and open your existing card.

Future stable GitHub releases appear under **Settings → System → Updates** after Marketplace checks GitHub. Keep the GitHub connection active. Review release notes and install the update when convenient.

### Installation och uppdateringar på svenska

Öppna **Inställningar → Marketplace → Lägg till från länk**. Anslut GitHub om du blir ombedd. Ange `https://github.com/ketchupkungen/Handla` och välj **Integration** om det behövs. Installera och starta om Home Assistant när du uppmanas. I äldre HACS använder du **Anpassade arkiv** med samma adress.

Om Handla redan finns, säkerhetskopiera först och behåll både konfigurationsposten och kontrollpanelen. **Tar du bort konfigurationsposten raderas listan.** Framtida versioner visas under **Inställningar → System → Uppdateringar** när Marketplace har kontrollerat GitHub.

## Install from the ZIP

1. Back up your Home Assistant configuration. Extract the archive and copy only `custom_components/handla` into `/config/custom_components/`. Check that `/config/custom_components/handla/manifest.json` exists.
2. Restart Home Assistant. Go to **Settings → Devices & services → Add integration → Handla**. Name the list, for example **Veckohandel**. Repeat to add another list.
3. Find the new entity ID in **Settings → Devices & services → Entities**. Refresh the browser or reopen the Companion app to load the bundled module.
4. Edit a dashboard, add a **Manual** card, and use your actual entity ID.

```yaml
type: custom:handla-card
entity: todo.veckohandel
```

Optional `language: sv` or `language: en` overrides the viewer's language. Optional `title: ICA Maxi` overrides the heading. The integration registers the module automatically. If the card is unknown, check that the integration loaded, then hard-refresh the frontend. The module path is `/handla/handla-card.js?v=1.0.0`.

## Installation på svenska

1. Säkerhetskopiera Home Assistant. Packa upp ZIP-filen och kopiera mappen `handla` från `custom_components` till `/config/custom_components/`.
2. Starta om Home Assistant. Välj **Inställningar → Enheter och tjänster → Lägg till integration → Handla**. Ge listan ett namn.
3. Kontrollera listans entitets-ID och ladda om webbsidan. Lägg till ett manuellt kort med YAML-koden ovan och byt till ditt entitets-ID.
4. Skriv exempelvis **Mjölk 2 L**, **500g köttfärs** eller **3 bananer**. Tryck på raden för att bocka av varan. Öppna **Köpta** för att ångra. Tryck på **•••** för att ändra mängd, välja kategori eller ta bort varan.

## Shopping and automations

Type one product per line of entry and press Enter or +. Try **2 L milk**, **frysta ärtor**, and **peanut butter** on the same list. Both dictionaries are always active. Tap a row to check it off. Open Purchased and tap again to undo. Use **•••** to edit, remove or override the category for this item. Choose Automatic to resume classification. Unknown items go to Other. Quantities remain in the native title and are separated visually on the card. Repeated entries remain separate.

Native actions work from Developer Tools and automations.

```yaml
action: todo.add_item
target:
  entity_id: todo.veckohandel
data:
  item: "500 g köttfärs"
```

The first description line stores a category marker such as `[handla:auto:protein]`. Native clients may display it. Notes below it are preserved. Removing the marker restores automatic grouping. A revision attribute triggers refreshes on connected cards. Purchases require a connection to Home Assistant. Simultaneous edits to the same item can overwrite each other. No cloud API, price tracking, offline queue or automatic learning is included.

## Maintenance

Home Assistant Core 2026.12.2 was used for API tests. The declared 2025.6 minimum is an estimate. No build step or external runtime packages are required. Storage uses Home Assistant Store version 1 under `.storage/handla.<entry_id>`. Writes are batched for half a second. Removing a configuration entry deletes its list. To roll back, restore a backup including the integration files, config entries and storage together.

See [verification and revision history](CHANGELOG.md).

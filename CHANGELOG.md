# Handla revision history

## 2026-12-14 · R3 · 1.1.0

The card and setup flow support **English and Swedish**. The card now follows the active Home Assistant language, including after a language change. Old card language overrides are ignored.

- Search a larger local catalog, including 2,606 food and dish records in both languages.
- Match Swedish compound words, common brands and small spelling mistakes. A specific product takes priority over a brand.
- Complete a name by tapping a suggestion or using arrow keys and Enter. Quantities stay in place.
- Remember a corrected category for the same product on the same list. Choose Automatic to reset the preference.
- Create, rename and remove categories with a name and icon. Removing a category reclassifies its items.

The original list storage stays in place. A separate local preferences file stores learned choices and custom categories. Existing manual choices seed the preferences on first upgrade. No dashboard edits are required. Back up before upgrading and restore the backup for a full rollback.

The dictionary tests check both names in every catalog row, common aliases and 48 extra cases. Core tests cover the native category action, 1.0 list migration, note preservation, preferences, reset and reload. Edge tests exercise completion, category changes and both languages with a simulated connection. A live upgrade is a separate check.

## 2026-12-14 · R2 · Distribution documentation

Added English and Swedish Marketplace and HACS instructions. The integration files are unchanged from 1.0.0. A live manual installation confirmed the Swedish setup flow, dashboard loading, classification of Swedish and English items, purchase reversal and refresh. No storage migration is needed.

## 2026-12-14 · Baseline R0

Empty project. No previous package, build pipeline or migration.

## 2026-12-14 · R1 · 1.0.0

Implemented native to-do entities, a config flow, bilingual classification, persistent per-item category overrides, a self-registering mobile dashboard module, a HACS repository layout, and tests. The description marker keeps classification available to native actions without a separate API. The Core test exposed a plain string status during save. The serializer now accepts both native enums and strings.

### Reproduce the local checks

Run from the repository root. Core tests used Python 3.14 and homeassistant==2026.12.2. Browser tests used Python 3.11, playwright==1.65.3 and installed Microsoft Edge. Use separate environments if needed.

```sh
ruff check .
node --check custom_components/handla/handla-card.js
python tests/dictionary.py
python tests/core.py
python tests/browser.py
```

The dictionary suite exercises all 537 normalized terms and 24 further cases. Core checks use real to-do handlers, the frontend URL manager and temporary Home Assistant storage with simulated HTTP registration and state publication. Edge checks use a simulated Home Assistant connection at phone widths with Swedish light and English dark views, touch controls, edits, failed adds, draft retention and completion reversal. No hosted CI, live HACS download, full server boot, physical phone or multi-device network test was performed.

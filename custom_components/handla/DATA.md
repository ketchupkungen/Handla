# Catalog source

The 2,606 food and dish records in `foods.json` are adapted from [Livsmedelsverket, the Swedish Food Agency](https://www.livsmedelsverket.se/om-oss/psidata/livsmedelsdatabasen), licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The source data is provided without warranties. The agency does not endorse the shopping categories or this integration.

Handla used the [Swedish export](https://dataportal.livsmedelsverket.se/livsmedel/api/v1/livsmedel?limit=3000&sprak=1) and the [English export](https://dataportal.livsmedelsverket.se/livsmedel/api/v1/livsmedel?limit=3000&sprak=2). Records have source version dates from June 29 to July 1, 2026. Only names are retained. The build tool pairs the records by food number, normalizes whitespace and assigns shopping categories.

The packaged snapshot works without API access. To reproduce it from matching exports, run `python tools/catalog.py food1.json food2.json` from the repository root. The tool rejects a changed sequence of food numbers. Review category assignments before adopting a newer export. The smaller `names.json` file contains everyday shopping names for suggestions.

"""Regression checks for the two simultaneous dictionaries and phrase precedence."""

import json
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "handla")
)
from groceries import CATALOG, LOOKUP, WORDS, classify, load_catalog

load_catalog()
assert len(CATALOG) > 4800
base = Path(__file__).resolve().parents[1] / "custom_components" / "handla"
rows = json.loads((base / "foods.json").read_text(encoding="utf-8"))
for category, sv, en in rows:
    for label in (sv, en):
        assert classify(label) == category, (label, category, classify(label))
for category, names in json.loads(
    (base / "names.json").read_text(encoding="utf-8")
).items():
    for labels in names.values():
        for label in labels:
            assert classify(label) == category, (label, category, classify(label))

for group, words in WORDS.items():
    for word in words.split("|"):
        assert classify(word) == group, word
cases = {
    "Mjölk 2L": "dairy",
    "2 l MJOLK": "dairy",
    "12 ägg": "dairy",
    "500g köttfärs": "protein",
    "3 bananer": "produce",
    "Frysta ärtor": "frozen",
    "toalettpapper": "home",
    "Ekologiska krossade tomater": "pantry",
    "Färsk basilika": "produce",
    "2,5 kg Granny Smith apples": "produce",
    "2 L oat milk": "dairy",
    "2 cans of coconut milk": "pantry",
    "milk chocolate": "snacks",
    "peanut butter": "pantry",
    "Vanilla ice cream": "frozen",
    "Frozen green beans": "frozen",
    "chicken stock": "pantry",
    "dishwasher tablets": "home",
    "3 packs of cat food": "pets",
    "paperwork": "other",
    "coffee filters": "home",
    "milkshakez": "other",
    "xyz": "other",
    "": "other",
    "bannaner": "produce",
    "bananna": "produce",
    "bananre": "produce",
    "bannana": "produce",
    "kvisttomater": "produce",
    "plommontomater": "produce",
    "miniplommontomater": "produce",
    "skogshallonsylt": "pantry",
    "frysta kvisttomater": "frozen",
    "Felix köttbullar": "protein",
    "Felix ketchup": "pantry",
    "Arla": "dairy",
    "Oatly": "dairy",
    "Bregott": "dairy",
    "Felix": "pantry",
    "Whiskas": "pets",
    "Oatly glass": "frozen",
    "chopped tomatoes": "pantry",
    "Kolsyrat vatten": "drinks",
    "skivad ost": "dairy",
    "Vegetable stock": "pantry",
    "Kombucha": "drinks",
    "Linsgroddar": "produce",
    "Grapeseed oil": "pantry",
}
for text, expected in cases.items():
    assert classify(text) == expected, text
print(
    len(LOOKUP) + len(CATALOG),
    "normalized keywords and",
    len(cases),
    "regression cases passed",
)

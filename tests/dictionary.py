"""Regression checks for the two simultaneous dictionaries and phrase precedence."""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "custom_components" / "handla")
)
from groceries import LOOKUP, WORDS, classify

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
}
for text, expected in cases.items():
    assert classify(text) == expected, text
print(len(LOOKUP), "normalized keywords and", len(cases), "regression cases passed")

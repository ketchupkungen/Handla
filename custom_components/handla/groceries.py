"""Classify Swedish and English shopping phrases without external services."""

import json
import re
import unicodedata
from pathlib import Path

# Exact multiword matches beat single tokens. Category order resolves ties.
WORDS = {
    "frozen": "frozen|fryst|frysta|djupfryst|frysvara|glass|ice cream|isglass|glasspinnar|fryst pizza|fryspizza|pommes|pommes frites|fish fingers|fiskpinnar|frysbär|glasstårta|sorbet|ice cubes|isbitar",
    "pets": "hundmat|kattmat|hundgodis|kattströ|kattsand|cat food|dog food|cat litter|dog treats|dog biscuits|kattgodis|fågelfrö",
    "home": "toalettpapper|toapapper|hushållspapper|toilet paper|toilet roll|paper towels|paper towel|kitchen roll|diskmedel|diskmaskinstabletter|maskindiskmedel|disktabletter|dishwasher tablets|dish soap|washing up liquid|laundry detergent|detergent|tvättmedel|sköljmedel|soppåsar|garbage bags|trash bags|bin bags|fryspåsar|foil|aluminiumfolie|plastfolie|bakplåtspapper|batterier|batteries|rengöringsmedel|servetter|napkins|disksvamp|diskborste|sponge|disktrasa|kaffefilter|coffee filters|kitchen paper|hand soap|soap|tvål|handtvål|tandkräm|tandborste|toothpaste|toothbrush|deodorant|schampo|shampoo|balsam|conditioner|duschkräm|shower gel|blöjor|diapers|nappies|baby wipes|våtservetter|bindor|tamponger|tampons|tissues|näsdukar",
    "pantry": "kokosmjölk|coconut milk|krossade tomater|chopped tomatoes|canned tomatoes|tomatpuré|tomato paste|peanut butter|jordnötssmör|olive oil|vegetable oil|olivolja|rapsolja|olja|oil|mjöl|vetemjöl|rågmjöl|flour|socker|strösocker|florsocker|sugar|salt|peppar|black pepper|svartpeppar|kanel|cinnamon|kryddor|spices|paprikapulver|curry|bakpulver|baking powder|baking soda|bikarbonat|vaniljsocker|kakao|cocoa|pasta|makaroner|spaghetti|penne|nudlar|noodles|ris|rice|basmatiris|jasminris|havregryn|oats|gröt|porridge|müsli|muesli|granola|cornflakes|flingor|cereal|honung|honey|sylt|jam|marmelad|syrup|sirap|ketchup|senap|mustard|majonnäs|mayonnaise|mayo|soja|soy sauce|vinäger|vinegar|buljong|stock cubes|chicken stock|beef stock|grönsaksbuljong|kycklingbuljong|pesto|salsa|sås|sauce|tonfisk på burk|canned tuna|oliver|olives|kikärtor|chickpeas|linser|lentils|bönor|beans|majs|corn|tacokrydda|quinoa|couscous|ströbröd|breadcrumbs",
    "drinks": "kaffe|coffee|kaffebönor|coffee beans|bryggkaffe|te|tea|juice|apelsinjuice|äppeljuice|saft|läsk|soda|cola|pepsi|lemonade|vatten|water|mineralvatten|bubbelvatten|öl|beer|vin|wine|cider|energidryck|energy drink|julmust|påskmust|smoothie|must",
    "snacks": "godis|candy|sweets|choklad|chocolate|milk chocolate|mjölkchoklad|chips|crisps|popcorn|nötter|nuts|mandlar|almonds|cashews|cashewnötter|jordnötter|peanuts|kakor|cookies|biscuits|kex|crackers|russin|raisins|tuggummi|gum|lakrits|cheese puffs|ostbågar",
    "bakery": "bröd|bread|limpa|rostbröd|toast|baguette|frallor|fralla|rolls|bun|buns|hamburgerbröd|hot dog buns|korvbröd|surdegsbröd|sourdough|knäckebröd|crispbread|tunnbröd|tortilla|tortillas|wraps|pitabröd|pita|bagels|croissants|croissant|kanelbullar|bullar|cake|tårta|muffins|rågbröd|garlic bread|vitlöksbröd",
    "dairy": "mjölk|milk|mellanmjölk|lättmjölk|standardmjölk|havremjölk|havredryck|oat milk|oat drink|mandelmjölk|almond milk|sojamjölk|laktosfri mjölk|butter|smör|bregott|margarin|margarine|ost|cheese|cream cheese|färskost|cheddar|parmesan|mozzarella|fetaost|feta|halloumi|hushållsost|riven ost|yoghurt|yogurt|yoghurtar|fil|filmjölk|kvarg|keso|grädde|cream|vispgrädde|matlagningsgrädde|gräddfil|crème fraîche|creme fraiche|sour cream|ägg|egg|eggs|jäst|yeast|kefir|vaniljsås|skyr",
    "protein": "kött|köttfärs|nötfärs|blandfärs|fläskfärs|kycklingfärs|färs|meat|mince|ground beef|beef|pork|lamb|lamm|nötkött|fläsk|fläskfilé|fläskkotlett|steak|biff|oxfilé|entrecote|kyckling|kycklingfilé|kycklingfiléer|kycklingbröst|chicken|kalkon|turkey|skinka|ham|bacon|korv|falukorv|prinskorv|sausage|sausages|salami|köttbullar|meatballs|hamburgare|burgers|fish|fisk|lax|salmon|torsk|cod|sill|herring|tonfisk|tuna|räkor|shrimp|prawns|tofu|quorn|vegofärs|tempeh|chorizo|laxfilé",
    "produce": "banan|bananer|banana|bananas|apple|apples|äpple|äpplen|päron|pear|pears|apelsin|apelsiner|orange|oranges|clementiner|satsumas|citron|citroner|lemon|lemons|lime|melon|vattenmelon|watermelon|grapes|vindruvor|druvor|mango|ananas|pineapple|avokado|avocado|avocados|kiwi|jordgubbar|strawberries|blåbär|blueberries|hallon|raspberries|bär|berries|frukt|fruit|grönsaker|vegetables|tomat|tomater|tomato|tomatoes|körsbärstomater|gurka|gurkor|cucumber|cucumbers|sallad|lettuce|salad|spenat|spinach|ruccola|potatis|färskpotatis|potato|potatoes|sötpotatis|morot|morötter|carrot|carrots|lök|gul lök|rödlök|vitlök|purjolök|garlic|onion|onions|leek|broccoli|blomkål|cauliflower|paprika|pepper|peppers|chili|chilli|zucchini|aubergine|eggplant|svamp|champinjoner|mushrooms|ärtor|peas|gröna bönor|green beans|vitkål|kål|cabbage|grönkål|kale|selleri|celery|ingefära|ginger|basilika|basil|dill|koriander|cilantro|persilja|parsley|sparris|asparagus|rädisor|rödbetor|beets|squash|pumpa|pumpkin|salladslök|palsternacka|plommon|peach|peaches|persika",
}
CATEGORIES = {*WORDS, "other", "prepared"}


def normalize(text):
    """Fold accents, punctuation and case into whole searchable tokens."""
    plain = unicodedata.normalize("NFKD", text.casefold())
    return " ".join(
        re.findall(
            r"[a-z0-9]+", "".join(c for c in plain if not unicodedata.combining(c))
        )
    )


LOOKUP = {
    normalize(term): group
    for group, terms in WORDS.items()
    for term in terms.split("|")
}


BRANDS = {
    "dairy": "arla bregott oatly valio alpro lindahls skånemejerier norrmejerier yoggi kvibille lurpak philadelphia flora becel milda",
    "pantry": "felix heinz barilla kungsörnen zeta mutti kikkoman knorr bong axa kelloggs",
    "bakery": "pågen polarbröd wasa leksands skogaholm",
    "snacks": "marabou olw estrella cloetta malaco haribo daim kexchoklad pringles oreo doritos",
    "drinks": "gevalia zoegas löfbergs festis loka ramlösa fanta sprite pepsi nocco lipton",
    "protein": "scan kronfågel guldfågeln kalles quorn",
    "pets": "whiskas pedigree purina sheba latz",
    "home": "yes finish ajax libresse pampers libero colgate sensodyne dove neutral grumme vanish",
    "frozen": "findus dafgårds magnum piggelin billys",
}
BRAND_LOOKUP = {
    normalize(w): group for group, words in BRANDS.items() for w in words.split()
}
SUFFIXES = {
    "produce": "tomater tomat bananer äpplen potatis morötter gurka paprika sallad lökar lök citroner päron jordgubbar vindruvor champinjoner kål",
    "bakery": "bröd bullar frallor baguette",
    "dairy": "mjölk yoghurt kvarg grädde ägg färskost",
    "protein": "korv kycklingfilé färs laxfilé skinka köttbullar",
    "pantry": "ketchup sås sylt puré mjöl olja vinäger krydda buljong pasta pulver",
    "snacks": "chips choklad godis nötter kex",
    "drinks": "juice must saft läsk kaffe dryck",
    "home": "tvål schampo papper diskmedel tvättmedel tandkräm",
    "frozen": "glass",
}
ENDING = sorted(
    ((normalize(w), group) for group, words in SUFFIXES.items() for w in words.split()),
    key=lambda t: -len(t[0]),
)
AMOUNT = r"\d+(?:[.,]\d+)?(?:\s*(?:kg|g|hg|mg|ml|cl|dl|l|liter|litres?|liters?|st|stycken|pcs|pieces?|pack|paket|pkt|förp|burkar|påsar|bottles?|bags?|cans?|oz|lbs?|x))?"
QUANTITY = re.compile(rf"^(?:{AMOUNT})\s+|\s+(?:{AMOUNT})$", re.IGNORECASE)
CATALOG = {}
SPELL = {}


def product_key(summary):
    """Ignore outer quantities in household preferences, keeping numbers inside names."""
    return normalize(QUANTITY.sub("", summary.strip()))


def edits(word):
    """Yield the original and each one-character deletion for indexed matching."""
    yield word
    for pos in range(len(word)):
        yield word[:pos] + word[pos + 1 :]


def load_catalog():
    """Read packaged data in the HA executor and build bounded matching indexes."""
    base = Path(__file__).parent
    records = json.loads((base / "foods.json").read_text(encoding="utf-8"))
    common = json.loads((base / "names.json").read_text(encoding="utf-8"))
    for group, names in common.items():
        for language in names.values():
            LOOKUP.update({normalize(name): group for name in language})
    for group, sv, en in records:
        for name in (sv, en):
            key = normalize(name)
            if key and key not in LOOKUP:
                CATALOG[key] = group
    for word in LOOKUP:
        if 5 <= len(word) <= 30 and word.isalpha():
            for key in edits(word):
                SPELL.setdefault(key, set()).add(word)


def typo(word):
    """Accept one insertion, deletion, substitution or adjacent swap if unambiguous."""
    if not 5 <= len(word) <= 30 or not word.isalpha():
        return None
    groups = set()
    for key in edits(word):
        for candidate in SPELL.get(key, ()):
            if len(candidate) == len(word):
                diffs = [i for i, (a, b) in enumerate(zip(candidate, word)) if a != b]
                if len(diffs) > 1:
                    i = diffs[0]
                    if (
                        len(diffs) != 2
                        or diffs[1] != i + 1
                        or word[i : i + 2] != candidate[i : i + 2][::-1]
                    ):
                        continue
            elif key not in {word, candidate}:
                continue
            groups.add(LOOKUP[candidate])
    return next(iter(groups)) if len(groups) == 1 else None


def classify(summary):
    """Match both languages locally, giving an explicit product priority over a brand."""
    key = product_key(summary)
    tokens = key.split()
    if group := LOOKUP.get(key) or CATALOG.get(normalize(summary)) or CATALOG.get(key):
        return group
    if {"frozen", "fryst", "frysta", "djupfryst", "djupfrysta", "frysvara"} & set(
        tokens
    ):
        return "frozen"
    words = [w for w in tokens if w not in BRAND_LOOKUP]
    for size in (4, 3, 2, 1):
        for start in range(len(words) - size + 1):
            phrase = " ".join(words[start : start + size])
            if group := LOOKUP.get(phrase) or CATALOG.get(phrase):
                return group
    for word in words:
        for ending, group in ENDING:
            if len(word) >= len(ending) + 2 and word.endswith(ending):
                return group
    for word in words:
        if group := typo(word):
            return group
    return next((BRAND_LOOKUP[w] for w in tokens if w in BRAND_LOOKUP), "other")

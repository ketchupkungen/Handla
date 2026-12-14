"""Classify Swedish and English shopping phrases without external services."""

import re
import unicodedata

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
CATEGORIES = {*WORDS, "other"}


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


def classify(summary):
    """Prefer frozen qualifiers, then the longest matching grocery phrase."""
    tokens = normalize(summary).split()
    if {"frozen", "fryst", "frysta", "djupfryst"} & set(tokens):
        return "frozen"
    for size in (3, 2, 1):
        for start in range(len(tokens) - size + 1):
            if group := LOOKUP.get(" ".join(tokens[start : start + size])):
                return group
    return "other"

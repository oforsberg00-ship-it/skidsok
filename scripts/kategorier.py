"""Skidsöks egen kategorisering: huvudkategori + underkategori utifrån källans kategori och annonsens rubrik.

Ändra eller lägg till sökord här. Reglerna prövas uppifrån och ner, första träffen vinner.
"""
import re

# Huvudkategorier i den ordning de visas på sajten: (id, namn)
SEKTIONER = [
    ("skidor", "Skidor & pjäxor"),
    ("snowboard", "Snowboard"),
    ("klader", "Kläder"),
    ("hjalmar", "Hjälmar & glasögon"),
    ("ovrigt", "Övrigt"),
]

# Traderas kategorinamn -> vår huvudkategori
FRAN_TRADERA = {
    "Slalom": "skidor",
    "Snowboard": "snowboard",
    "Skidkläder": "klader",
    "Hjälmar & skidglasögon": "hjalmar",
    "Övrigt alpint": "ovrigt",
}

# Regler som gäller oavsett källans kategori (säljare väljer ofta fel kategori).
GLOBALT = [
    ("klader", r"jack|byx|overall|handsk|tumvant|vantar\b|underställ|mössa|skidställ|anorak|fleece|termo|pants\b|\bbib\b"),
    ("hjalmar", r"hjälm|helmet|goggles?|skidglasögon|crossglasögon|ryggskydd"),
    ("ovrigt", r"väska|\bbag\b|snowboardbag|skidbag|ryggsäck|fodral|backpack"),
]
FRAN_OVRIGT = [
    ("snowboard", r"snowboard"),
    ("skidor", r"skidor|pjäx|bindning|stavar|\bski\b"),
]

# Underkategorier per huvudkategori: (namn, sökord, undantag). Första träffen vinner.
UNDER = {
    "skidor": [
        ("Paket & set", r"\b(set|paket|komplett)\b|skidor.*(pjäx|stavar)|pjäx.*skidor", None),
        ("Skidor", r"skidor|twin ?tip|\d{3}\s?cm|\[\d{2,3}\]\s?cm", r"pjäx|\bboots?\b|mondo"),
        ("Pjäxor", r"pjäx|pjäs|\bboots?\b|skor|mondo|känga|(strl?|stl|storlek)\.?\s?\d{2}", None),
        ("Bindningar", r"bindning", None),
        ("Stavar", r"stav(ar)?\b|\bpoles?\b", None),
        ("Skidor", r"skid|slalom|\bski\b|freeride|carving", None),
    ],
    "snowboard": [
        ("Paket & set", r"\b(set|paket|komplett)\b|snowboardpaket|med .*bindning", None),
        ("Boots", r"boots?|skor|pjäx|känga|kängor|liner", None),
        ("Bindningar", r"bindning|binding", None),
        ("Brädor", r"bräda|board|snowboard|\d{3}\s?(cm|w)?\b", None),
    ],
    "klader": [
        ("Skidställ & set", r"skidställ|skidset|\bset\b|jacka och byx|jacka \+ byx", None),
        ("Overaller", r"overall|onepiece|one piece|\bsuit\b|skiddräkt", None),
        ("Jackor", r"jack|anorak|parkas?\b|shell|väst", None),
        ("Byxor", r"byx|pants|\bbib\b|hängsle", None),
        ("Underställ & mellanlager", r"underställ|merino|base ?layer|fleece|tröj|mellanlager|långkalsong", None),
        ("Handskar & vantar", r"handsk|vant|glove|mitt", None),
        ("Mössor & halsdukar", r"möss|halsduk|buff|balaclava|luva|tub|pannband", None),
    ],
    "hjalmar": [
        ("Skidglasögon", r"glasögon|goggles?|googles|lins|\bmask\b|tear.?offs?", None),
        ("Hjälmar", r"hjälm|helmet", None),
        ("Ryggskydd & skydd", r"ryggskydd|skydd|protect|väst", None),
    ],
    "ovrigt": [
        ("Väskor & bagar", r"väska|\bbag\b|skidbag|fodral|ryggsäck|backpack", None),
        ("Vallning & service", r"vall|wax|slip|verktyg", None),
        ("Lavinutrustning", r"lavin|sond|spade|shovel|transceiver|sändare|airbag", None),
    ],
}

BARN = re.compile(r"\b(barn|junior|jr|kids?|ungdom|flick|pojk|girls?|boys?)\b|barnskid|barnpjäx|barnhjälm|\b(9[0-9]|1[0-6][0-9])\s?cl\b", re.I)
_C = lambda p: re.compile(p, re.I) if p else None
_GLOBALT = [(s, _C(p)) for s, p in GLOBALT]
_FRAN_OVRIGT = [(s, _C(p)) for s, p in FRAN_OVRIGT]
_UNDER = {s: [(n, _C(p), _C(x)) for n, p, x in regler] for s, regler in UNDER.items()}


def huvudkategori(tradera_grupp: str, rubrik: str) -> str:
    for sektion, regex in _GLOBALT:
        if regex.search(rubrik):
            return sektion
    sektion = FRAN_TRADERA.get(tradera_grupp, "ovrigt")
    if sektion == "ovrigt":
        for kandidat, regex in _FRAN_OVRIGT:
            if regex.search(rubrik):
                return kandidat
    return sektion


def kategorisera(tradera_grupp: str, rubrik: str) -> tuple[str, str]:
    sektion = huvudkategori(tradera_grupp, rubrik)
    for namn, regex, undantag in _UNDER.get(sektion, []):
        if regex.search(rubrik) and not (undantag and undantag.search(rubrik)):
            return sektion, namn
    return sektion, "Övrigt"


def ar_barn(rubrik: str) -> bool:
    return bool(BARN.search(rubrik))


# Kön utifrån rubriken. Barn går före, eftersom "flick"/"pojk" annars kan tolkas fel.
_DAM = re.compile(r"\b(dam|dames?|damer|women'?s?|wmns|womens|woman|lady|ladies|tjej|kvinna)\b|dammodell|damjacka|dambyxor|damskid|dampjäx|\bw\b(?=\s*(stl|strl|storlek|size|xs|s|m|l|xl|\d))|\(w\)", re.I)
_HERR = re.compile(r"\b(herr|herrar|men'?s?|mens|man|kille)\b|herrmodell|herrjacka|herrbyxor|herrskid|herrpjäx|\(m\)", re.I)
_UNISEX = re.compile(r"\bunisex\b", re.I)


_STORLEK = re.compile(r"\b(?:st|stl|strl|storlek|size|eu|lk)\.?\s*:?\s*(\d{2,3})(?:\s*[-/]\s*(\d{2,3}))?\b", re.I)
_BARNSTORLEK = re.compile(r"\b(8[0-9]|9[0-9]|1[0-6][0-9]|170)\s*/\s*(9[0-9]|1[0-7][0-9])\b")


def kon(rubrik: str, sektion: str | None = None) -> str | None:
    """Returnerar "barn", "dam", "herr", "unisex" eller None om det inte går att avgöra.

    Ordning: uttryckligt ord i rubriken går först. För kläder används sedan storleken:
    80–170 = barnstorlek, 32–44 = damstorlek, 46–60 = herrstorlek (svensk standard)."""
    if ar_barn(rubrik):
        return "barn"
    dam, herr = bool(_DAM.search(rubrik)), bool(_HERR.search(rubrik))
    if _UNISEX.search(rubrik) or (dam and herr):
        return "unisex"
    if dam:
        return "dam"
    if herr:
        return "herr"
    if sektion == "klader":
        if _BARNSTORLEK.search(rubrik):
            return "barn"
        m = _STORLEK.search(rubrik)
        if m:
            n = int(m.group(1))
            if 80 <= n <= 170:
                return "barn"
            if 32 <= n <= 44:
                return "dam"
            if 46 <= n <= 60:
                return "herr"
    return None

"""
Shared constants and confirmed species names for fixture generation and test assertions.

FIXTURE_SKIP_MSG — standard pytest.skip reason when fixtures are absent.
PORTAL_SPECIES   — non-Symbiota APIs, keyed by the api_name used in fixtures/.
SYMBIOTA_PORTAL_SPECIES — Symbiota portals, keyed by display_name from scripts.apis_pipe.config.

Each entry carries: accepted, synonym_a, synonym_b (empty string → skip), nonexistent.
Extensions (json/xml/html/csv) are specific to fixture generation and stay in generate_fixtures.py.
"""

FIXTURE_SKIP_MSG = "Fixture not generated yet — run: python tests/apis_pipe/generate_fixtures.py"

PORTAL_SPECIES: dict[str, dict[str, str]] = {
    "gbif": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "Agaricus aureolus",
        "nonexistent": "Not species",
    },
    "col": {
        "accepted": "Quercus robur",
        "synonym_a": "Quercus atrosanguinea",
        "synonym_b": "Quercus feminea",
        "nonexistent": "Not species",
    },
    "genbank": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "",
        "nonexistent": "Not species",
    },
    "index_fungorum": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "Amanita formosa",
        "nonexistent": "Not species",
    },
    "mushroomobs": {
        "accepted": "Agaricus arvensis",
        "synonym_a": "Phaeomarasmius chiliotrichi",
        "synonym_b": "Agaricus exquisitus",
        "nonexistent": "Not species",
    },
    "tropicos": {
        "accepted": "Betula pendula",
        "synonym_a": "Betula verrucosa",
        "synonym_b": "Betula talassica",
        "nonexistent": "Not species",
    },
    "itis": {
        "accepted": "Quercus rubra",
        "synonym_a": "Quercus borealis",
        "synonym_b": "Quercus maxima",
        "nonexistent": "Not species",
    },
    "fishbase": {
        "accepted": "Gadus morhua",
        "synonym_a": "Gadus callarias",
        "synonym_b": "Morhua vulgaris",
        "nonexistent": "Not species",
    },
}

SYMBIOTA_PORTAL_SPECIES: dict[str, dict[str, str]] = {
    "MyCoPortal": {
        "accepted": "Agaricus arvensis",
        "synonym_a": "Agaricus fissuratus",
        "synonym_b": "Psalliota arvensis",
        "nonexistent": "Not species",
    },
    "Lichen Portal": {
        "accepted": "Xanthoria parietina",
        "synonym_a": "Geissodea parietina",
        "synonym_b": "Xanthoria extanea",
        "nonexistent": "Not species",
    },
    "Bryophyte Portal": {
        "accepted": "Pohlia nutans",
        "synonym_a": "Bryum afronutans",
        "synonym_b": "Pohlia polygama",
        "nonexistent": "Not species",
    },
    "CCH2": {
        "accepted": "Heteromeles arbutifolia",
        "synonym_a": "Heteromeles fremontiana",
        "synonym_b": "Photinia arbutifolia",
        "nonexistent": "Not species",
    },
    "SERNEC": {
        "accepted": "Magnolia grandiflora",
        "synonym_a": "Magnolia foetida",
        "synonym_b": "Magnolia tomentosa",
        "nonexistent": "Not species",
    },
    "NANSH": {
        "accepted": "Magnolia grandiflora",
        "synonym_a": "Magnolia foetida",
        "synonym_b": "Magnolia tomentosa",
        "nonexistent": "Not species",
    },
    "Algae Herbarium Portal": {
        "accepted": "Ulva intestinalis",
        "synonym_a": "Ilea intestinalis",
        "synonym_b": "Tetraspora intestinalis",
        "nonexistent": "Not species",
    },
    "Pterido Portal": {
        "accepted": "Dryopteris filix-mas",
        "synonym_a": "Filix filix-mas",
        "synonym_b": "Polystichum polysorum",
        "nonexistent": "Not species",
    },
    "CNH": {
        "accepted": "Impatiens capensis",
        "synonym_a": "Impatiens biflora",
        "synonym_b": "Impatiens fulva",
        "nonexistent": "Not species",
    },
    "Mid-Atlantic Herbaria Consortium": {
        "accepted": "Quercus rubra",
        "synonym_a": "Quercus borealis",
        "synonym_b": "Quercus maxima",
        "nonexistent": "Not species",
    },
    "swbiodiversity": {
        "accepted": "Quercus rubra",
        "synonym_a": "Quercus borealis",
        "synonym_b": "Quercus maxima",
        "nonexistent": "Not species",
    },
}

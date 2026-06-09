"""
generate_fixtures.py — Make real API calls and save raw responses as fixture files.

Run once from the project root to populate tests/apis_pipe/fixtures/.
After running, review each file to confirm the structure matches what the
code expects before committing.

Usage:
    python tests/apis_pipe/generate_fixtures.py
    python tests/apis_pipe/generate_fixtures.py --api gbif
    python tests/apis_pipe/generate_fixtures.py --api gbif --scenario accepted
    python tests/apis_pipe/generate_fixtures.py --api symbiota/mycoportal
    python tests/apis_pipe/generate_fixtures.py --api symbiota  # all portals

Scenarios generated per API:
    accepted    — a species that is the accepted name in that database
    synonym_a   — a species that is a synonym in that database
    synonym_b   — a second synonym (for symmetry tests; leave blank to skip)
    nonexistent — a name that does not exist ("Not species")

For each scenario the script calls and saves the output of:
    _fetch_query_data
    _fetch_synonym_data              (skipped when query returns empty)
    _fetch_synonym_search_term_data  (skipped when query returns empty)

Files are written as:
    fixtures/<api>/query_<scenario>.<ext>
    fixtures/<api>/synonym_data_<scenario>.<ext>
    fixtures/<api>/search_term_data_<scenario>.<ext>

Supported extensions (determined by the method's return type):
    .json  — dict or list
    .xml   — xml.etree.ElementTree.Element
    .html  — raw HTML string (str)
    .csv   — raw CSV string (str)

Symbiota portals are stored under fixtures/symbiota/<portal_id>/ so that each
portal's fixtures are kept separate. Use "--api symbiota" to generate all
portals, or "--api symbiota/mycoportal" for a single portal.
"""

import argparse
import sys
from pathlib import Path

# Allow running from any directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from dotenv import load_dotenv

load_dotenv(PROJECT_ROOT / ".env")

from scripts.utils.normalize_strings import normalize_scientific_name

from tests.apis_pipe.conftest import save_fixture

# ---------------------------------------------------------------------------
# Non-Symbiota APIs
#
# synonym_b is only needed when supports_symmetric_search = True.
# Leave it as "" to skip the synonym_b fixtures.
# ---------------------------------------------------------------------------

SCENARIOS: dict[str, dict[str, str]] = {
    "gbif": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "",  # fill in a second synonym to enable symmetry fixtures
        "nonexistent": "Not species",
    },
    "col": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "",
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
        "synonym_b": "",
        "nonexistent": "Not species",
    },
    "mushroomobs": {
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "",
        "nonexistent": "Not species",
    },
    "tropicos": {
        "accepted": "Quercus robur",
        "synonym_a": "Quercus pedunculata",
        "synonym_b": "",
        "nonexistent": "Not species",
    },
}

# File extensions for each method's return type, keyed by api_name.
EXTENSIONS: dict[str, dict[str, str]] = {
    "gbif": {
        "query": "json",
        "synonym_data": "json",
        "search_term_data": "json",
    },
    "col": {
        "query": "json",
        "synonym_data": "json",
        "search_term_data": "json",
    },
    "genbank": {
        "query": "json",
        "synonym_data": "xml",
        "search_term_data": "xml",
    },
    "index_fungorum": {
        "query": "xml",
        "synonym_data": "xml",
        "search_term_data": "json",  # always []
    },
    "mushroomobs": {
        "query": "json",
        "synonym_data": "json",
        "search_term_data": "json",
    },
    "tropicos": {
        "query": "json",
        "synonym_data": "json",
        "search_term_data": "json",
    },
}

# ---------------------------------------------------------------------------
# Symbiota portals
#
# Each portal is an independent SymbiotaAPI instance with its own fixture
# directory at fixtures/symbiota/<portal_id>/.
#
# "extensions" mirrors the non-Symbiota format above.
# _fetch_synonym_data fetches HTML internally but returns a parsed list[dict],
# so synonym_data is saved as JSON.  If a future portal returns raw HTML from
# _fetch_synonym_data, change that entry to "html".
#
# Fill in accepted/synonym_a species appropriate for each portal's taxon group.
# Leave synonym_b as "" until you have confirmed synonyms in that portal.
# ---------------------------------------------------------------------------

SYMBIOTA_PORTALS: dict[str, dict] = {
    "mycoportal": {
        "base_url": "https://mycoportal.org/portal",
        "accepted": "Amanita muscaria",
        "synonym_a": "Agaricus muscarius",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "lichen": {
        "base_url": "https://lichenportal.org/portal",
        "accepted": "",  # fill in: a lichen species accepted in this portal
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "bryophyte": {
        "base_url": "https://bryophyteportal.org/portal",
        "accepted": "",  # fill in: a bryophyte species accepted in this portal
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "cch2": {
        "base_url": "https://cch2.org/portal",
        "accepted": "",  # fill in: a California plant species
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "sernec": {
        "base_url": "https://sernecportal.org/portal",
        "accepted": "",
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "nansh": {
        "base_url": "https://nansh.org/portal",
        "accepted": "",
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "macroalgae": {
        "base_url": "https://macroalgae.org/portal",
        "accepted": "",  # fill in: a macroalgae species
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "pterido": {
        "base_url": "https://pteridoportal.org/portal",
        "accepted": "",  # fill in: a fern species
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "neherbaria": {
        "base_url": "https://neherbaria.org/portal",
        "accepted": "",
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "midatlantic": {
        "base_url": "https://midatlanticherbaria.org/portal",
        "accepted": "",
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
    "swbiodiversity": {
        "base_url": "https://swbiodiversity.org/seinet",
        "accepted": "",
        "synonym_a": "",
        "synonym_b": "",
        "nonexistent": "Not species",
        "extensions": {
            "query": "json",
            "synonym_data": "json",
            "search_term_data": "json",
        },
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _build_api(api_name: str):
    """
    Construct a SpeciesAPI instance.

    For Symbiota, pass "symbiota/<portal_id>" (e.g. "symbiota/mycoportal").
    """
    if api_name == "gbif":
        from scripts.apis_pipe.gbif import GBIFAPI

        return GBIFAPI()
    if api_name == "col":
        from scripts.apis_pipe.col import COLAPI

        return COLAPI()
    if api_name == "genbank":
        from scripts.apis_pipe.genbank import GenBankAPI

        return GenBankAPI()
    if api_name == "index_fungorum":
        from scripts.apis_pipe.index_fungorum import IndexFungorumAPI

        return IndexFungorumAPI()
    if api_name == "mushroomobs":
        from scripts.apis_pipe.mushroomobs import MushroomObserverAPI

        return MushroomObserverAPI()
    if api_name == "tropicos":
        from scripts.apis_pipe.tropicos import TropicosAPI

        return TropicosAPI()
    if api_name.startswith("symbiota/"):
        portal_id = api_name.split("/", 1)[1]
        if portal_id not in SYMBIOTA_PORTALS:
            raise ValueError(f"Unknown Symbiota portal: {portal_id!r}")
        cfg = SYMBIOTA_PORTALS[portal_id]
        from scripts.apis_pipe.symbiota import SymbiotaAPI

        return SymbiotaAPI(base_url=cfg["base_url"], portal_name=portal_id)
    raise ValueError(f"Unknown api_name: {api_name!r}")


def generate_for_scenario(
    api_name: str, scenario_label: str, species_name: str, ext: dict[str, str]
) -> None:
    """
    Call the three fetch methods for one (api, scenario, species) triple and
    write the results to fixture files under fixtures/<api_name>/.

    For Symbiota portals, api_name is "symbiota/<portal_id>" so fixtures land
    in fixtures/symbiota/<portal_id>/.
    """
    if not species_name:
        print(f"  [{api_name}/{scenario_label}] species name is blank — skipping.")
        return

    print(f"  [{api_name}/{scenario_label}] querying for {species_name!r} …")

    try:
        api = _build_api(api_name)
    except Exception as e:
        print(f"  [{api_name}] could not construct API instance: {e}")
        return

    name = normalize_scientific_name(species_name)

    # --- query ---
    try:
        query_data = api._fetch_query_data(name)
    except Exception as e:
        print(f"  [{api_name}/{scenario_label}] _fetch_query_data raised {e!r}")
        return

    save_fixture(query_data, api_name, f"query_{scenario_label}.{ext['query']}")
    print(
        f"  [{api_name}/{scenario_label}] saved query_{scenario_label}.{ext['query']}"
    )

    if api._is_empty(query_data):
        print(
            f"  [{api_name}/{scenario_label}] query returned empty — skipping synonym fetch."
        )
        return

    # --- synonym_data ---
    try:
        synonym_data = api._fetch_synonym_data(query_data)
    except Exception as e:
        print(f"  [{api_name}/{scenario_label}] _fetch_synonym_data raised {e!r}")
        return

    save_fixture(
        synonym_data, api_name, f"synonym_data_{scenario_label}.{ext['synonym_data']}"
    )
    print(
        f"  [{api_name}/{scenario_label}] saved synonym_data_{scenario_label}.{ext['synonym_data']}"
    )

    # --- search_term_data ---
    try:
        search_term_data = api._fetch_synonym_search_term_data(query_data, synonym_data)
    except Exception as e:
        print(
            f"  [{api_name}/{scenario_label}] _fetch_synonym_search_term_data raised {e!r}"
        )
        return

    save_fixture(
        search_term_data,
        api_name,
        f"search_term_data_{scenario_label}.{ext['search_term_data']}",
    )
    print(
        f"  [{api_name}/{scenario_label}] saved search_term_data_{scenario_label}.{ext['search_term_data']}"
    )


def _scenario_items(scenario_map: dict, scenario_filter: str | None):
    """Return (label, species) pairs to generate, optionally filtered."""
    label_map = {
        "accepted": (scenario_map["accepted"],),
        "synonym_a": (scenario_map["synonym_a"],),
        "synonym_b": (scenario_map["synonym_b"],),
        "nonexistent": (scenario_map["nonexistent"],),
    }
    if scenario_filter:
        if scenario_filter not in label_map:
            raise ValueError(
                f"Unknown scenario {scenario_filter!r}. Choose from {list(label_map)}"
            )
        return [(scenario_filter, label_map[scenario_filter][0])]
    return [(k, v[0]) for k, v in label_map.items()]


def generate_all(
    api_filter: str | None = None, scenario_filter: str | None = None
) -> None:
    # --- Non-Symbiota APIs ---
    non_symbiota = list(SCENARIOS.keys())
    if api_filter and not api_filter.startswith("symbiota"):
        non_symbiota = [api_filter] if api_filter in SCENARIOS else []

    for api_name in non_symbiota:
        print(f"\n=== {api_name} ===")
        try:
            items = _scenario_items(SCENARIOS[api_name], scenario_filter)
        except ValueError as e:
            print(f"  {e}")
            continue
        for label, species in items:
            generate_for_scenario(api_name, label, species, EXTENSIONS[api_name])

    # --- Symbiota portals ---
    if api_filter and not api_filter.startswith("symbiota"):
        return  # non-symbiota filter; don't touch symbiota

    if api_filter and api_filter.startswith("symbiota/"):
        portal_id = api_filter.split("/", 1)[1]
        portals_to_run = (
            {portal_id: SYMBIOTA_PORTALS[portal_id]}
            if portal_id in SYMBIOTA_PORTALS
            else {}
        )
    else:
        portals_to_run = SYMBIOTA_PORTALS

    for portal_id, cfg in portals_to_run.items():
        fixture_api_name = f"symbiota/{portal_id}"
        print(f"\n=== {fixture_api_name} ===")
        try:
            items = _scenario_items(cfg, scenario_filter)
        except ValueError as e:
            print(f"  {e}")
            continue
        for label, species in items:
            generate_for_scenario(fixture_api_name, label, species, cfg["extensions"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate API fixture files for unit tests."
    )
    parser.add_argument(
        "--api",
        help=(
            "Generate fixtures for one API only. "
            "Use 'symbiota' for all portals or 'symbiota/<portal_id>' for one "
            "(e.g. symbiota/mycoportal)."
        ),
    )
    parser.add_argument(
        "--scenario",
        help="Generate one scenario only (accepted|synonym_a|synonym_b|nonexistent)",
    )
    args = parser.parse_args()
    generate_all(api_filter=args.api, scenario_filter=args.scenario)
    print("\nDone. Review each file in tests/apis_pipe/fixtures/ before committing.")

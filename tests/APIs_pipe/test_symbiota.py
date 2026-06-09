"""
Unit and integration tests for SymbiotaAPI — one test class pair per portal.

Fixtures live under tests/APIs_pipe/fixtures/symbiota/<portal_id>/ so each
portal's raw API responses are kept separate.

Factory functions (_make_unit_tests, _make_integration_tests) generate the
test classes to avoid duplicating fixture wiring eleven times. All shared test
logic stays in BaseAPIUnitTests / BaseAPIIntegrationTests.

Per-portal unit test classes: Test<PortalId>UnitTests
Per-portal integration test classes: Test<PortalId>IntegrationTests

Run unit tests (mocked, no network):
    pytest tests/APIs_pipe/test_symbiota.py -m "not integration"

Run integration tests for one portal (live network):
    pytest tests/APIs_pipe/test_symbiota.py::TestMycoportalIntegrationTests -m integration
"""

import pytest

from scripts.APIs_pipe.symbiota import SymbiotaAPI
from tests.APIs_pipe.conftest import load_fixture
from tests.APIs_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.APIs_pipe.template_unit_tests import BaseAPIUnitTests

_SKIP = "Fixture not generated yet — run: python tests/APIs_pipe/generate_fixtures.py"
_FAKE_URL = "https://fake-symbiota-portal.example.com/portal"

# Portal registry: portal_id → (base_url, known_accepted_name)
# known_accepted_name drives test_get_synonyms_synonym_input_contains_accepted_name.
# Leave it as "" for portals whose accepted-name species are not yet confirmed.
_PORTALS: dict[str, tuple[str, str]] = {
    "mycoportal":    ("https://mycoportal.org/portal",             "Amanita muscaria"),
    "lichen":        ("https://lichenportal.org/portal",            ""),
    "bryophyte":     ("https://bryophyteportal.org/portal",         ""),
    "cch2":          ("https://cch2.org/portal",                    ""),
    "sernec":        ("https://sernecportal.org/portal",            ""),
    "nansh":         ("https://nansh.org/portal",                   ""),
    "macroalgae":    ("https://macroalgae.org/portal",              ""),
    "pterido":       ("https://pteridoportal.org/portal",           ""),
    "neherbaria":    ("https://neherbaria.org/portal",              ""),
    "midatlantic":   ("https://midatlanticherbaria.org/portal",     ""),
    "swbiodiversity":("https://swbiodiversity.org/seinet",          ""),
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load(portal_id: str, filename: str):
    """Load a fixture for a specific portal, skipping if not yet generated."""
    data = load_fixture(f"symbiota/{portal_id}", filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


def _try_load(portal_id: str, filename: str):
    """Load a fixture for a specific portal, returning None (not skipping) if absent."""
    return load_fixture(f"symbiota/{portal_id}", filename)


# ---------------------------------------------------------------------------
# Shared Symbiota-specific unit tests (not portal-specific)
# Defined once and mixed into every unit test class via the factory.
# ---------------------------------------------------------------------------

class _SymbiotaSharedUnitTests:
    """Extra Symbiota-specific tests injected into every per-portal unit class."""

    def test_extract_internal_id_reads_tid(self, api_instance):
        assert api_instance._extract_internal_id({"tid": "42"}) == "42"

    def test_extract_internal_accepted_id_accepted_status(self, api_instance):
        assert api_instance._extract_internal_accepted_id({"tid": "10", "status": "accepted"}) == "10"

    def test_extract_internal_accepted_id_synonym_follows_accepted(self, api_instance):
        data = {"tid": "10", "status": "synonym", "accepted": {"tid": "20"}}
        assert api_instance._extract_internal_accepted_id(data) == "20"

    def test_extract_internal_accepted_id_unknown_status_raises(self, api_instance):
        with pytest.raises(ValueError, match="Unrecognised status"):
            api_instance._extract_internal_accepted_id({"tid": "1", "status": "unknown"})

    def test_extract_synonym_pairs_parses_italic_entries(self, api_instance):
        html = '<i>Agaricus muscarius</i> (L.) Lam., <i>Amanita muscaria var. alba</i> (Vittad.)'
        pairs = api_instance._extract_synonym_pairs(html)
        names = [p[0] for p in pairs]
        assert "Agaricus muscarius" in names
        assert all(not api_instance._is_infraspecific(n) for n in names)

    def test_compile_synonyms_deduplicates_case_insensitively(self, api_instance):
        api_instance.accepted_id = "1"
        data = [
            {"name": "Agaricus muscarius", "author": "Lam."},
            {"name": "agaricus muscarius", "author": "Lam."},
        ]
        result = api_instance._compile_synonyms(data)
        assert len(result) == 1

    def test_compile_search_term_skips_infraspecific(self, api_instance):
        api_instance.accepted_id = "1"
        assert api_instance._compile_synonym_search_term(
            {"sciname": "Amanita muscaria var. alba", "author": ""}
        ) == []

    def test_compile_search_term_returns_record_for_valid_name(self, api_instance):
        api_instance.accepted_id = "99"
        result = api_instance._compile_synonym_search_term(
            {"sciname": "Amanita muscaria", "author": "(L.) Lam."}
        )
        assert len(result) == 1
        assert result[0]["name"] == "Amanita muscaria"


# ---------------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------------

def _make_unit_tests(portal_id: str, known_accepted: str) -> type:
    """Return a BaseAPIUnitTests subclass wired to fixtures/symbiota/<portal_id>/."""

    class _UnitTests(_SymbiotaSharedUnitTests, BaseAPIUnitTests):
        supports_symmetric_search = True
        known_accepted_name = known_accepted

        @pytest.fixture
        def api_instance(self):
            return SymbiotaAPI(base_url=_FAKE_URL, portal_name=portal_id)

        @pytest.fixture
        def empty_search_term_input(self):
            return {}

        # accepted scenario
        @pytest.fixture
        def mock_query_accepted(self):
            return _load(portal_id, "query_accepted.json")

        @pytest.fixture
        def mock_synonym_data_accepted(self):
            return _load(portal_id, "synonym_data_accepted.json")

        @pytest.fixture
        def mock_search_term_data_accepted(self):
            return _load(portal_id, "search_term_data_accepted.json")

        # synonym scenario
        @pytest.fixture
        def mock_query_synonym(self):
            return _load(portal_id, "query_synonym_a.json")

        @pytest.fixture
        def mock_synonym_data_synonym(self):
            return _load(portal_id, "synonym_data_synonym_a.json")

        @pytest.fixture
        def mock_search_term_data_synonym(self):
            return _load(portal_id, "search_term_data_synonym_a.json")

        # nonexistent scenario
        @pytest.fixture
        def mock_query_nonexistent(self):
            return _load(portal_id, "query_nonexistent.json")

        # symmetry — synonym_b
        @pytest.fixture
        def mock_query_synonym_b(self):
            return _try_load(portal_id, "query_synonym_b.json")

        @pytest.fixture
        def mock_synonym_data_synonym_b(self):
            return _try_load(portal_id, "synonym_data_synonym_b.json")

        @pytest.fixture
        def mock_search_term_data_synonym_b(self):
            return _try_load(portal_id, "search_term_data_synonym_b.json")

    name = f"Test{portal_id.replace('-', '').title()}UnitTests"
    _UnitTests.__name__ = name
    _UnitTests.__qualname__ = name
    return _UnitTests


def _make_integration_tests(portal_id: str, base_url: str) -> type:
    """Return a BaseAPIIntegrationTests subclass for a live portal."""

    class _IntegrationTests(BaseAPIIntegrationTests):
        fetch_query_response_keys = ["tid", "sciname"]

        @pytest.fixture(scope="class")
        def api_instance(self):
            return SymbiotaAPI(base_url=base_url, portal_name=portal_id)

        @pytest.fixture(scope="class")
        def valid_species_name(self):
            # Use the known_accepted_name if set, otherwise skip.
            accepted = _PORTALS[portal_id][1]
            if not accepted:
                pytest.skip(f"No accepted species configured for portal {portal_id!r}.")
            return accepted

    name = f"Test{portal_id.replace('-', '').title()}IntegrationTests"
    _IntegrationTests.__name__ = name
    _IntegrationTests.__qualname__ = name
    return _IntegrationTests


# ---------------------------------------------------------------------------
# Generate one test class pair per portal
# ---------------------------------------------------------------------------

for _portal_id, (_base_url, _known_accepted) in _PORTALS.items():
    globals()[f"Test{_portal_id.replace('-', '').title()}UnitTests"] = (
        _make_unit_tests(_portal_id, _known_accepted)
    )
    globals()[f"Test{_portal_id.replace('-', '').title()}IntegrationTests"] = (
        _make_integration_tests(_portal_id, _base_url)
    )

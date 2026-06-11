"""
Unit and integration tests for SymbiotaAPI — one test class pair per portal.

Fixtures live under tests/apis_pipe/fixtures/symbiota/<display_name>/ so each
portal's raw API responses are kept separate.

Factory functions (_make_unit_tests, _make_integration_tests) generate the
test classes to avoid duplicating fixture wiring eleven times. All shared test
logic stays in BaseAPIUnitTests / BaseAPIIntegrationTests.

Per-portal unit test classes: Test<DisplayName>UnitTests
Per-portal integration test classes: Test<DisplayName>IntegrationTests

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_symbiota.py -m "not integration"

Run integration tests for one portal (live network):
    pytest tests/apis_pipe/test_symbiota.py::TestMyCoPortalIntegrationTests -m integration
"""

import pytest

from scripts.apis_pipe.config import SYMBIOTA_PORTAL_BY_NAME
from scripts.apis_pipe.symbiota import SymbiotaAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, SYMBIOTA_PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_SKIP = FIXTURE_SKIP_MSG

# Portal registry: display_name → known_accepted_name.
#
# display_name     — must match a key in scripts.apis_pipe.config.SYMBIOTA_PORTAL_BY_NAME
#                    and is used as the fixture directory (fixtures/symbiota/<display_name>/).
# known_accepted_name — drives test_get_synonyms_synonym_input_contains_accepted_name
#                       and provides valid_species_name for integration tests.
_PORTALS: dict[str, str] = {
    name: cfg["accepted"] for name, cfg in SYMBIOTA_PORTAL_SPECIES.items()
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _load(portal_name: str, filename: str):
    """Load a fixture for a specific portal, skipping if not yet generated."""
    data = load_fixture(f"symbiota/{portal_name}", filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


def _try_load(portal_name: str, filename: str):
    """Load a fixture for a specific portal, returning None (not skipping) if absent."""
    return load_fixture(f"symbiota/{portal_name}", filename)


# ---------------------------------------------------------------------------
# Shared Symbiota-specific unit tests (not portal-specific)
# Defined once and mixed into every unit test class via the factory.
# ---------------------------------------------------------------------------


class _SymbiotaSharedUnitTests:
    """Extra Symbiota-specific tests injected into every per-portal unit class."""

    def test_extract_internal_id_reads_tid(self, api_instance, mock_query_accepted):
        assert api_instance._extract_internal_id(mock_query_accepted) == mock_query_accepted["tid"]

    def test_extract_internal_accepted_id_accepted_status(
        self, api_instance, mock_search_term_data_synonym
    ):
        # search_term_data for a synonym input resolves to the accepted taxon record.
        # Skip if this portal's fixture did not resolve to status="accepted"
        # (e.g. configured species are inverted for this portal).
        if mock_search_term_data_synonym.get("status") != "accepted":
            pytest.skip(
                f"search_term_data_synonym has status={mock_search_term_data_synonym.get('status')!r};"
                " cannot exercise the accepted path."
            )
        assert api_instance._extract_internal_accepted_id(
            mock_search_term_data_synonym
        ) == mock_search_term_data_synonym["tid"]

    def test_extract_internal_accepted_id_synonym_follows_accepted(self, api_instance):
        # status="synonym" path: no fixture contains this structure.
        data = {"tid": "10", "status": "synonym", "accepted": {"tid": "20"}}
        assert api_instance._extract_internal_accepted_id(data) == "20"

    def test_extract_internal_accepted_id_unknown_status_raises(self, api_instance):
        with pytest.raises(ValueError, match="Unrecognised status"):
            api_instance._extract_internal_accepted_id(
                {"tid": "1", "status": "unknown"}
            )

    def test_extract_synonym_pairs_parses_italic_entries(self, api_instance):
        # HTML is an intermediate value not stored in any fixture.
        html = "<i>Agaricus muscarius</i> (L.) Lam., <i>Amanita muscaria var. alba</i> (Vittad.)"
        pairs = api_instance._extract_synonym_pairs(html)
        names = [p[0] for p in pairs]
        assert "Agaricus muscarius" in names
        assert all(not api_instance._is_infraspecific(n) for n in names)

    def test_compile_synonyms_deduplicates_case_insensitively(self, api_instance):
        # Deliberate duplicate not present in any fixture.
        api_instance.accepted_id = "1"
        data = [
            {"name": "Agaricus muscarius", "author": "Lam."},
            {"name": "agaricus muscarius", "author": "Lam."},
        ]
        result = api_instance._compile_synonyms(data)
        assert len(result) == 1

    def test_compile_search_term_skips_infraspecific(self, api_instance):
        # Infraspecific name not present in any fixture.
        api_instance.accepted_id = "1"
        assert (
            api_instance._compile_synonym_search_term(
                {"sciname": "Amanita muscaria var. alba", "author": ""}
            )
            == []
        )

    def test_compile_search_term_returns_record_for_valid_name(
        self, api_instance, mock_search_term_data_synonym
    ):
        api_instance.accepted_id = str(mock_search_term_data_synonym["tid"])
        result = api_instance._compile_synonym_search_term(mock_search_term_data_synonym)
        assert len(result) == 1
        assert result[0]["genus"] == mock_search_term_data_synonym["unitName1"]
        assert result[0]["species"] == mock_search_term_data_synonym["unitName2"]


# ---------------------------------------------------------------------------
# Factories
# ---------------------------------------------------------------------------


def _make_unit_tests(portal_name: str, known_accepted: str) -> type:
    """Return a BaseAPIUnitTests subclass wired to fixtures/symbiota/<portal_name>/."""

    class _UnitTests(_SymbiotaSharedUnitTests, BaseAPIUnitTests):
        supports_symmetric_search = True
        known_accepted_name = known_accepted

        @pytest.fixture
        def api_instance(self):
            return SymbiotaAPI(portal_name=portal_name)

        @pytest.fixture
        def empty_search_term_input(self):
            return {}

        # accepted scenario
        @pytest.fixture
        def mock_query_accepted(self):
            return _load(portal_name, "query_accepted.json")

        @pytest.fixture
        def mock_synonym_data_accepted(self):
            return _load(portal_name, "synonym_data_accepted.json")

        @pytest.fixture
        def mock_search_term_data_accepted(self):
            return _load(portal_name, "search_term_data_accepted.json")

        # synonym scenario
        @pytest.fixture
        def mock_query_synonym(self):
            return _load(portal_name, "query_synonym_a.json")

        @pytest.fixture
        def mock_synonym_data_synonym(self):
            return _load(portal_name, "synonym_data_synonym_a.json")

        @pytest.fixture
        def mock_search_term_data_synonym(self):
            return _load(portal_name, "search_term_data_synonym_a.json")

        # nonexistent scenario
        @pytest.fixture
        def mock_query_nonexistent(self):
            return _load(portal_name, "query_nonexistent.json")

        # symmetry — synonym_b
        @pytest.fixture
        def mock_query_synonym_b(self):
            return _try_load(portal_name, "query_synonym_b.json")

        @pytest.fixture
        def mock_synonym_data_synonym_b(self):
            return _try_load(portal_name, "synonym_data_synonym_b.json")

        @pytest.fixture
        def mock_search_term_data_synonym_b(self):
            return _try_load(portal_name, "search_term_data_synonym_b.json")

    name = f"Test{portal_name.replace(' ', '').replace('-', '')}UnitTests"
    _UnitTests.__name__ = name
    _UnitTests.__qualname__ = name
    return _UnitTests


def _make_integration_tests(portal_name: str) -> type:
    """Return a BaseAPIIntegrationTests subclass for a live portal."""

    class _IntegrationTests(BaseAPIIntegrationTests):
        fetch_query_response_keys = ["tid"]

        @pytest.fixture(scope="class")
        def api_instance(self):
            return SymbiotaAPI(portal_name=portal_name)

        @pytest.fixture(scope="class")
        def valid_species_name(self):
            known_accepted = _PORTALS[portal_name]
            if not known_accepted:
                pytest.skip(
                    f"No accepted species configured for portal {portal_name!r}."
                )
            return known_accepted

    name = f"Test{portal_name.replace(' ', '').replace('-', '')}IntegrationTests"
    _IntegrationTests.__name__ = name
    _IntegrationTests.__qualname__ = name
    return _IntegrationTests


# ---------------------------------------------------------------------------
# Generate one test class pair per portal
# ---------------------------------------------------------------------------

for _portal_name, _known_accepted in _PORTALS.items():
    globals()[f"Test{_portal_name.replace(' ', '').replace('-', '')}UnitTests"] = _make_unit_tests(
        _portal_name, _known_accepted
    )
    globals()[f"Test{_portal_name.replace(' ', '').replace('-', '')}IntegrationTests"] = (
        _make_integration_tests(_portal_name)
    )

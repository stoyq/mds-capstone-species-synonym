"""
Unit and integration tests for GBIFAPI.

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_gbif.py -m "not integration"

Run integration tests (live network):
    pytest tests/apis_pipe/test_gbif.py -m integration
"""

import pytest

from scripts.apis_pipe.gbif import GBIFAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "gbif"
_SKIP = FIXTURE_SKIP_MSG


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


class TestGBIFUnitTests(BaseAPIUnitTests):
    supports_symmetric_search = True
    known_accepted_name = PORTAL_SPECIES["gbif"]["accepted"]

    @pytest.fixture
    def api_instance(self):
        return GBIFAPI()

    # accepted scenario
    @pytest.fixture
    def mock_query_accepted(self):
        return _json("query_accepted.json")

    @pytest.fixture
    def mock_synonym_data_accepted(self):
        return _json("synonym_data_accepted.json")

    @pytest.fixture
    def mock_search_term_data_accepted(self):
        return _json("search_term_data_accepted.json")

    # synonym scenario
    @pytest.fixture
    def mock_query_synonym(self):
        return _json("query_synonym_a.json")

    @pytest.fixture
    def mock_synonym_data_synonym(self):
        return _json("synonym_data_synonym_a.json")

    @pytest.fixture
    def mock_search_term_data_synonym(self):
        return _json("search_term_data_synonym_a.json")

    # nonexistent scenario
    @pytest.fixture
    def mock_query_nonexistent(self):
        return _json("query_nonexistent.json")

    @pytest.fixture
    def empty_search_term_input(self):
        # _compile_synonym_search_term does data["canonicalName"], so pass a
        # dict with an empty canonicalName to exercise the early-return path.
        return {"canonicalName": ""}

    # symmetry — synonym_b (fill SCENARIOS["gbif"]["synonym_b"] then regenerate)
    @pytest.fixture
    def mock_query_synonym_b(self):
        return load_fixture(_API, "query_synonym_b.json")  # None until generated

    @pytest.fixture
    def mock_synonym_data_synonym_b(self):
        return load_fixture(_API, "synonym_data_synonym_b.json")

    @pytest.fixture
    def mock_search_term_data_synonym_b(self):
        return load_fixture(_API, "search_term_data_synonym_b.json")

    # --- GBIF-specific extra unit tests ---

    def test_extract_publication_year_parses_gbif_format(
        self, api_instance, mock_synonym_data_accepted
    ):
        published_in = mock_synonym_data_accepted[0]["publishedIn"]
        year = api_instance._extract_publication_year(published_in)
        assert year.isdigit() and len(year) == 4

    def test_extract_publication_year_returns_empty_when_absent(self, api_instance):
        # Edge case: no year present in the string; no fixture contains this.
        assert api_instance._extract_publication_year("No year here") == ""

    def test_extract_publication_name_strips_year_prefix(
        self, api_instance, mock_synonym_data_accepted
    ):
        published_in = mock_synonym_data_accepted[0]["publishedIn"]
        year = api_instance._extract_publication_year(published_in)
        name = api_instance._extract_publication_name(published_in)
        assert f"({year})" not in name
        assert len(name) > 0

    def test_extract_internal_id_uses_usage_key(
        self, api_instance, mock_query_accepted
    ):
        assert api_instance._extract_internal_id(mock_query_accepted) == str(
            mock_query_accepted["usageKey"]
        )

    def test_extract_internal_id_falls_back_to_key(self, api_instance):
        # Fallback path when usageKey absent; not present in any fixture.
        assert api_instance._extract_internal_id({"key": 99}) == "99"

    def test_extract_internal_accepted_id_uses_accepted_usage_key(
        self, api_instance, mock_query_synonym
    ):
        assert api_instance._extract_internal_accepted_id(mock_query_synonym) == str(
            mock_query_synonym["acceptedUsageKey"]
        )

    def test_extract_internal_accepted_id_falls_back_to_usage_key(
        self, api_instance, mock_query_accepted
    ):
        # Accepted records have no acceptedUsageKey; method falls back to usageKey.
        assert api_instance._extract_internal_accepted_id(mock_query_accepted) == str(
            mock_query_accepted["usageKey"]
        )


class TestGBIFIntegrationTests(BaseAPIIntegrationTests):
    fetch_query_response_keys = ["matchType", "usageKey", "canonicalName"]

    @pytest.fixture(scope="class")
    def api_instance(self):
        return GBIFAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Amanita muscaria"

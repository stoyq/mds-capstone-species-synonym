"""
Unit and integration tests for COLAPI (Catalogue of Life).

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_col.py -m "not integration"

Run integration tests (live network):
    pytest tests/apis_pipe/test_col.py -m integration
"""

import pytest

from scripts.apis_pipe.col import COLAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "col"
_SKIP = FIXTURE_SKIP_MSG


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


class TestCOLUnitTests(BaseAPIUnitTests):
    supports_symmetric_search = True
    known_accepted_name = PORTAL_SPECIES["col"]["accepted"]

    @pytest.fixture
    def api_instance(self):
        return COLAPI()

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
        # _compile_synonym_search_term calls .get() on the dict; {} produces
        # an empty sci_name and triggers the early return.
        return {}

    # symmetry — synonym_b
    @pytest.fixture
    def mock_query_synonym_b(self):
        return load_fixture(_API, "query_synonym_b.json")

    @pytest.fixture
    def mock_synonym_data_synonym_b(self):
        return load_fixture(_API, "synonym_data_synonym_b.json")

    @pytest.fixture
    def mock_search_term_data_synonym_b(self):
        return load_fixture(_API, "search_term_data_synonym_b.json")

    # --- COL-specific extra unit tests ---

    def test_extract_internal_accepted_id_uses_accepted_record(self, api_instance):
        results = [
            {"id": "col-accepted-1", "usage": {"status": "accepted"}},
            {
                "id": "col-syn-1",
                "usage": {"status": "synonym", "parentId": "col-accepted-1"},
            },
        ]
        assert api_instance._extract_internal_accepted_id(results) == "col-accepted-1"

    def test_extract_internal_accepted_id_falls_back_to_parent_id(self, api_instance):
        results = [
            {
                "id": "col-syn-1",
                "usage": {"status": "synonym", "parentId": "col-accepted-99"},
            },
        ]
        assert api_instance._extract_internal_accepted_id(results) == "col-accepted-99"

    def test_extract_internal_accepted_id_raises_when_no_parent(self, api_instance):
        results = [
            {"id": "col-syn-1", "usage": {"status": "synonym", "parentId": None}},
        ]
        with pytest.raises(LookupError):
            api_instance._extract_internal_accepted_id(results)


class TestCOLIntegrationTests(BaseAPIIntegrationTests):
    fetch_query_response_keys = ["result"]

    @pytest.fixture(scope="class")
    def api_instance(self):
        return COLAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Amanita muscaria"

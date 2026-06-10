"""
Unit and integration tests for IndexFungorumAPI.

IndexFungorum uses XML throughout:
  - _fetch_query_data  → ET.Element  (single record element)
  - _fetch_synonym_data → ET.Element  (NamesByCurrentKey root)
  - _fetch_synonym_search_term_data → []  (always empty; accepted name is
    already included in _compile_synonyms via NamesByCurrentKey)

So empty_synonym_input overrides to ET.Element("empty"),
and empty_search_term_input stays as [].

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_index_fungorum.py -m "not integration"

Run integration tests (live network):
    pytest tests/apis_pipe/test_index_fungorum.py -m integration
"""

import xml.etree.ElementTree as ET

import pytest

from scripts.apis_pipe.index_fungorum import IndexFungorumAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "index_fungorum"
_SKIP = FIXTURE_SKIP_MSG

_TAGS = IndexFungorumAPI._TAGS


def _xml(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


class TestIndexFungorumUnitTests(BaseAPIUnitTests):
    supports_symmetric_search = True
    known_accepted_name = PORTAL_SPECIES["index_fungorum"]["accepted"]

    @pytest.fixture
    def api_instance(self):
        return IndexFungorumAPI()

    # _compile_synonyms takes ET.Element
    @pytest.fixture
    def empty_synonym_input(self):
        return ET.Element("empty")

    # _compile_synonym_search_term always takes [] (always returns [])
    @pytest.fixture
    def empty_search_term_input(self):
        return []

    # accepted scenario
    @pytest.fixture
    def mock_query_accepted(self):
        return _xml("query_accepted.xml")

    @pytest.fixture
    def mock_synonym_data_accepted(self):
        return _xml("synonym_data_accepted.xml")

    @pytest.fixture
    def mock_search_term_data_accepted(self):
        # _fetch_synonym_search_term_data always returns []
        return _json("search_term_data_accepted.json")

    # synonym scenario
    @pytest.fixture
    def mock_query_synonym(self):
        return _xml("query_synonym_a.xml")

    @pytest.fixture
    def mock_synonym_data_synonym(self):
        return _xml("synonym_data_synonym_a.xml")

    @pytest.fixture
    def mock_search_term_data_synonym(self):
        return _json("search_term_data_synonym_a.json")

    # nonexistent scenario
    @pytest.fixture
    def mock_query_nonexistent(self):
        # _fetch_query_data returns None when no match; _is_empty(None) is True
        return _json("query_nonexistent.json")

    # symmetry — synonym_b
    @pytest.fixture
    def mock_query_synonym_b(self):
        return load_fixture(_API, "query_synonym_b.xml")

    @pytest.fixture
    def mock_synonym_data_synonym_b(self):
        return load_fixture(_API, "synonym_data_synonym_b.xml")

    @pytest.fixture
    def mock_search_term_data_synonym_b(self):
        return load_fixture(_API, "search_term_data_synonym_b.json")

    # --- IndexFungorum-specific unit tests ---

    def test_compile_synonym_search_term_always_returns_empty(self, api_instance):
        # This API intentionally returns [] from this method because the
        # accepted name is already captured in _compile_synonyms.
        assert api_instance._compile_synonym_search_term([]) == []

    def test_compile_synonyms_filters_non_species_rank(self, api_instance):
        xml_str = (
            "<root>"
            "<IndexFungorum>"
            f"<{_TAGS['name']}>Amanita muscaria</{_TAGS['name']}>"
            f"<{_TAGS['rank']}>var.</{_TAGS['rank']}>"
            f"<{_TAGS['record_id']}>1</{_TAGS['record_id']}>"
            "</IndexFungorum>"
            "</root>"
        )
        elem = ET.fromstring(xml_str)
        result = api_instance._compile_synonyms(elem)
        assert result == [], "Non-species rank should be filtered out"

    def test_compile_synonyms_includes_species_rank(self, api_instance):
        xml_str = (
            "<root>"
            "<IndexFungorum>"
            f"<{_TAGS['name']}>Amanita muscaria</{_TAGS['name']}>"
            f"<{_TAGS['rank']}>sp.</{_TAGS['rank']}>"
            f"<{_TAGS['record_id']}>123</{_TAGS['record_id']}>"
            "</IndexFungorum>"
            "</root>"
        )
        elem = ET.fromstring(xml_str)
        result = api_instance._compile_synonyms(elem)
        assert len(result) == 1
        assert result[0]["genus"] == "Amanita"
        assert result[0]["species"] == "muscaria"

    def test_extract_internal_accepted_id(self, api_instance):
        xml_str = (
            f"<IndexFungorum>"
            f"<{_TAGS['current_key']}>999</{_TAGS['current_key']}>"
            f"</IndexFungorum>"
        )
        elem = ET.fromstring(xml_str)
        assert api_instance._extract_internal_accepted_id(elem) == "999"


class TestIndexFungorumIntegrationTests(BaseAPIIntegrationTests):
    # Index Fungorum returns an ET.Element from _fetch_query_data,
    # so key-based checks don't apply the same way; we override the check.
    fetch_query_response_keys = []

    @pytest.fixture(scope="class")
    def api_instance(self):
        return IndexFungorumAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Amanita muscaria"

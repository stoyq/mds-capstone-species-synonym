"""
Unit and integration tests for GenBankAPI (NCBI Entrez).

GenBank's _fetch_synonym_data and _fetch_synonym_search_term_data both return
ET.Element, so the empty_synonym_input / empty_search_term_input fixtures are
overridden to provide ET.Element("empty").

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_genbank.py -m "not integration"

Run integration tests (live network):
    pytest tests/apis_pipe/test_genbank.py -m integration
"""

import xml.etree.ElementTree as ET

import pytest

from scripts.apis_pipe.genbank import GenBankAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "genbank"
_SKIP = FIXTURE_SKIP_MSG


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


def _xml(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


class TestGenBankUnitTests(BaseAPIUnitTests):
    supports_symmetric_search = True
    known_accepted_name = PORTAL_SPECIES["genbank"]["accepted"]

    @pytest.fixture
    def api_instance(self):
        return GenBankAPI()

    # GenBank compile methods both take ET.Element
    @pytest.fixture
    def empty_synonym_input(self):
        return ET.Element("empty")

    @pytest.fixture
    def empty_search_term_input(self):
        return ET.Element("empty")

    # accepted scenario
    @pytest.fixture
    def mock_query_accepted(self):
        return _json("query_accepted.json")

    @pytest.fixture
    def mock_synonym_data_accepted(self):
        return _xml("synonym_data_accepted.xml")

    @pytest.fixture
    def mock_search_term_data_accepted(self):
        # _fetch_synonym_search_term_data returns synonym_data unchanged
        return _xml("synonym_data_accepted.xml")

    # synonym scenario
    @pytest.fixture
    def mock_query_synonym(self):
        return _json("query_synonym_a.json")

    @pytest.fixture
    def mock_synonym_data_synonym(self):
        return _xml("synonym_data_synonym_a.xml")

    @pytest.fixture
    def mock_search_term_data_synonym(self):
        return _xml("synonym_data_synonym_a.xml")

    # nonexistent scenario
    @pytest.fixture
    def mock_query_nonexistent(self):
        return _json("query_nonexistent.json")

    # symmetry — synonym_b
    @pytest.fixture
    def mock_query_synonym_b(self):
        return load_fixture(_API, "query_synonym_b.json")

    @pytest.fixture
    def mock_synonym_data_synonym_b(self):
        return load_fixture(_API, "synonym_data_synonym_b.xml")

    @pytest.fixture
    def mock_search_term_data_synonym_b(self):
        return load_fixture(_API, "synonym_data_synonym_b.xml")

    # --- GenBank-specific extra unit tests ---

    def test_fetch_query_data_returns_empty_when_no_id_list(
        self, api_instance, monkeypatch, mock_query_accepted
    ):
        empty = {
            **mock_query_accepted,
            "esearchresult": {**mock_query_accepted["esearchresult"], "idlist": []},
        }
        monkeypatch.setattr(api_instance, "_fetch_JSON", lambda *a, **kw: empty)
        result = api_instance._fetch_query_data("Amanita muscaria")
        assert api_instance._is_empty(result)

    def test_fetch_query_data_returns_data_when_id_found(
        self, api_instance, monkeypatch, mock_query_accepted
    ):
        monkeypatch.setattr(
            api_instance, "_fetch_JSON", lambda *a, **kw: mock_query_accepted
        )
        result = api_instance._fetch_query_data("Amanita muscaria")
        assert result == mock_query_accepted

    def test_compile_synonyms_skips_taxa_without_other_names(self, api_instance):
        # Edge case: Taxon with no OtherNames element; not present in any fixture.
        xml_str = "<TaxaSet><Taxon><TaxId>1</TaxId></Taxon></TaxaSet>"
        elem = ET.fromstring(xml_str)
        assert api_instance._compile_synonyms(elem) == []

    def test_compile_synonym_search_term_extracts_scientific_name(
        self, api_instance, mock_search_term_data_synonym
    ):
        result = api_instance._compile_synonym_search_term(mock_search_term_data_synonym)
        sci_name = mock_search_term_data_synonym.find("Taxon/ScientificName").text
        parts = sci_name.split()
        assert len(result) == 1
        assert result[0]["genus"] == parts[0]
        assert result[0]["species"] == parts[1]


class TestGenBankIntegrationTests(BaseAPIIntegrationTests):
    fetch_query_response_keys = ["esearchresult"]

    @pytest.fixture(scope="class")
    def api_instance(self):
        return GenBankAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Amanita muscaria"

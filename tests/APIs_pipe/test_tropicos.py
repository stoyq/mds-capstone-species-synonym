"""
Unit and integration tests for TropicosAPI.

TropicosAPI requires a TROPICOS_API_KEY environment variable. Unit tests
inject a fake key via monkeypatch so no real key is needed.  Integration tests
are skipped automatically when the key is absent.

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_tropicos.py -m "not integration"

Run integration tests (live network, requires TROPICOS_API_KEY):
    pytest tests/apis_pipe/test_tropicos.py -m integration
"""

import os

import pytest

from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "tropicos"
_SKIP = FIXTURE_SKIP_MSG
_FAKE_KEY = "test-key-for-unit-tests"


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


def _make_api(monkeypatch):
    """Construct a TropicosAPI with a fake key injected via monkeypatch."""
    monkeypatch.setenv("TROPICOS_API_KEY", _FAKE_KEY)
    from scripts.apis_pipe.tropicos import TropicosAPI

    return TropicosAPI()


class TestTropicosUnitTests(BaseAPIUnitTests):
    supports_symmetric_search = True
    known_accepted_name = PORTAL_SPECIES["tropicos"]["accepted"]

    @pytest.fixture
    def api_instance(self, monkeypatch):
        return _make_api(monkeypatch)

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

    # --- Tropicos-specific extra unit tests ---

    def test_constructor_raises_without_api_key(self, monkeypatch):
        monkeypatch.delenv("TROPICOS_API_KEY", raising=False)
        from scripts.apis_pipe.tropicos import TropicosAPI

        with pytest.raises(ValueError, match="TROPICOS_API_KEY"):
            TropicosAPI()

    def test_extract_internal_id_returns_string(self, api_instance):
        result = api_instance._extract_internal_id([{"NameId": 12345}])
        assert result == "12345"

    def test_extract_internal_id_raises_when_missing(self, api_instance):
        with pytest.raises(LookupError):
            api_instance._extract_internal_id([{}])

    def test_compile_synonyms_skips_infraspecific(self, api_instance):
        data = [
            {"SynonymName": {"ScientificName": "Quercus robur var. test", "NameId": 1}}
        ]
        assert api_instance._compile_synonyms(data) == []

    def test_compile_synonyms_includes_valid_species(self, api_instance):
        data = [
            {
                "SynonymName": {
                    "ScientificName": "Quercus pedunculata",
                    "NameId": 2,
                    "Author": "Ehrh.",
                }
            }
        ]
        result = api_instance._compile_synonyms(data)
        assert len(result) == 1
        assert result[0]["genus"] == "Quercus"
        assert result[0]["species"] == "pedunculata"

    def test_compile_search_term_returns_empty_for_infraspecific(self, api_instance):
        data = [{"ScientificName": "Quercus robur var. robur", "NameId": 1}]
        assert api_instance._compile_synonym_search_term(data) == []

    def test_compile_search_term_returns_record_for_valid_species(self, api_instance):
        data = [{"ScientificName": "Quercus robur", "NameId": 99, "Author": "L."}]
        result = api_instance._compile_synonym_search_term(data)
        assert len(result) == 1
        assert result[0]["genus"] == "Quercus"
        assert result[0]["species"] == "robur"


class TestTropicosIntegrationTests(BaseAPIIntegrationTests):
    fetch_query_response_keys = ["ScientificName", "NameId"]

    @pytest.fixture(scope="class")
    def api_instance(self):
        key = os.getenv("TROPICOS_API_KEY")
        if not key:
            pytest.skip(
                "TROPICOS_API_KEY not set — skipping Tropicos integration tests."
            )
        from scripts.apis_pipe.tropicos import TropicosAPI

        return TropicosAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Quercus robur"

    @pytest.mark.integration
    def test_query_response_has_expected_keys(self, api_instance, valid_species_name):
        """Tropicos returns a list; check keys on the first item."""
        import requests

        try:
            result = api_instance._fetch_query_data(valid_species_name)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout) as e:
            pytest.skip(f"API unreachable: {e}")
        if not result:
            pytest.skip(f"No data returned for {valid_species_name!r}")
        first = result[0]
        for key in self.fetch_query_response_keys:
            assert key in first, (
                f"Expected key {key!r} missing from Tropicos query response."
            )

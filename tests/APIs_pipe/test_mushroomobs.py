"""
Unit and integration tests for MushroomObserverAPI.

MushroomObserver does not distinguish accepted names from synonyms in the same
way as taxonomy databases; all names in a synonym group are treated equally.
Symmetric search is therefore not guaranteed and is set to False.

Run unit tests (mocked, no network):
    pytest tests/apis_pipe/test_mushroomobs.py -m "not integration"

Run integration tests (live network):
    pytest tests/apis_pipe/test_mushroomobs.py -m integration
"""

import pytest

from scripts.apis_pipe.mushroomobs import MushroomObserverAPI
from tests.apis_pipe.config import FIXTURE_SKIP_MSG, PORTAL_SPECIES
from tests.apis_pipe.conftest import load_fixture
from tests.apis_pipe.template_integration_tests import BaseAPIIntegrationTests
from tests.apis_pipe.template_unit_tests import BaseAPIUnitTests

_API = "mushroomobs"
_SKIP = FIXTURE_SKIP_MSG


def _json(filename):
    data = load_fixture(_API, filename)
    if data is None:
        pytest.skip(_SKIP)
    return data


class TestMushroomObsUnitTests(BaseAPIUnitTests):
    # MO does not resolve synonyms via an accepted-ID lookup, so symmetric
    # search is not guaranteed.  Set to True once the known bug is fixed
    # (see mushroomobs.py _compile_synonym_search_term TODO).
    supports_symmetric_search = False
    known_accepted_name = PORTAL_SPECIES["mushroomobs"]["accepted"]

    @pytest.fixture
    def api_instance(self):
        return MushroomObserverAPI()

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

    # --- MushroomObs-specific extra unit tests ---

    def test_compile_synonyms_skips_misspellings(self, api_instance):
        data = [{"name": "Amanitaa muscaria", "misspelled": True}]
        assert api_instance._compile_synonyms(data) == []

    def test_compile_synonyms_skips_sp_placeholder(self, api_instance):
        data = [{"name": "Amanita sp.", "misspelled": False}]
        assert api_instance._compile_synonyms(data) == []

    def test_compile_synonyms_skips_infraspecific(self, api_instance):
        data = [{"name": "Amanita muscaria var. muscaria", "misspelled": False}]
        assert api_instance._compile_synonyms(data) == []

    def test_compile_synonyms_accepts_valid_binomial(self, api_instance):
        data = [{"name": "Agaricus muscarius", "misspelled": False, "author": "Lam."}]
        result = api_instance._compile_synonyms(data)
        assert len(result) == 1
        assert result[0]["genus"] == "Agaricus"
        assert result[0]["species"] == "muscarius"

    def test_compile_search_term_skips_misspellings(self, api_instance):
        data = [{"name": "Amanitaa muscaria", "misspelled": True}]
        assert api_instance._compile_synonym_search_term(data) == []

    def test_compile_search_term_returns_first_valid_binomial(self, api_instance):
        data = [
            {"name": "Amanita sp.", "misspelled": False},
            {"name": "Amanita muscaria", "misspelled": False, "author": "(L.) Lam."},
        ]
        result = api_instance._compile_synonym_search_term(data)
        assert len(result) == 1
        assert result[0]["genus"] == "Amanita"
        assert result[0]["species"] == "muscaria"


class TestMushroomObsIntegrationTests(BaseAPIIntegrationTests):
    fetch_query_response_keys = ["results"]

    @pytest.fixture(scope="class")
    def api_instance(self):
        return MushroomObserverAPI()

    @pytest.fixture(scope="class")
    def valid_species_name(self):
        return "Amanita muscaria"

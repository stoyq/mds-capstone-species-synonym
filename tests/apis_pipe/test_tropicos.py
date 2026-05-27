"""
Contract tests for ``scripts.apis_pipe.tropicos.TropicosAPI``.

Tests make real HTTP calls to the Tropicos API and require a registered API
key to be present in the ``TROPICOS_API_KEY`` environment variable. All tests
in this module are skipped automatically when the key is absent.

``TropicosAPI.occurrences()`` is a deliberate no-op and is covered by a
standalone test.

Run from the project root::

    pytest tests/apis_pipe/test_tropicos.py -v
"""

import os

import pytest

from scripts.apis_pipe.tropicos import TropicosAPI
from tests.apis_pipe.template_pipetests import PipeSynonymsTests


def _get_api():
    """
    Instantiate ``TropicosAPI``, skipping the test if no API key is configured.

    Returns
    -------
    TropicosAPI
        A ready-to-use ``TropicosAPI`` instance.
    """
    key = os.environ.get("TROPICOS_API_KEY", "")
    if not key:
        pytest.skip("TROPICOS_API_KEY is not set -- skipping Tropicos tests")
    return TropicosAPI(api_key=key)


class TestTropicosSynonyms(PipeSynonymsTests):
    """Contract tests for ``TropicosAPI.synonyms()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``TropicosAPI`` client, or skip if the API key is absent.

        Returns
        -------
        TropicosAPI
            A ready-to-use ``TropicosAPI`` instance authenticated with
            ``TROPICOS_API_KEY``.
        """
        return _get_api()

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in Tropicos.

        Returns
        -------
        str
            The binomial name ``"Rosa canina"``.
        """
        return "Rosa canina"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in Tropicos.

        Returns
        -------
        str
            The binomial name ``"Arabidopsis thaliana"``.
        """
        return "Arabidopsis thaliana"


class TestTropicosNoOccurrences:
    """Verify that ``TropicosAPI.occurrences()`` is a no-op that returns an empty list."""

    def test_occurrences_returns_empty_list(self):
        """``TropicosAPI.occurrences()`` must return ``[]`` for any input."""
        api = _get_api()
        assert api.occurrences("Rosa canina") == []

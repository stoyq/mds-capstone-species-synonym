"""
Contract tests for ``scripts.apis_pipe.index_fungorum.IndexFungorumAPI``.

Tests make real HTTP calls to the Index Fungorum ASMX web service; no
authentication is required. ``IndexFungorumAPI.occurrences()`` is a deliberate
no-op and is covered by a standalone test.

Run from the project root::

    pytest tests/apis_pipe/test_index_fungorum.py -v
"""

import pytest

from scripts.apis_pipe.index_fungorum import IndexFungorumAPI
from tests.apis_pipe.template_pipetests import PipeSynonymsTests


class TestIndexFungorumSynonyms(PipeSynonymsTests):
    """Contract tests for ``IndexFungorumAPI.synonyms()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``IndexFungorumAPI`` client.

        Returns
        -------
        IndexFungorumAPI
            A ready-to-use ``IndexFungorumAPI`` instance.
        """
        return IndexFungorumAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in Index Fungorum.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in Index Fungorum but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Candelariella antennaria"``.
        """
        return "Candelariella antennaria"


class TestIndexFungorumNoOccurrences:
    """Verify that ``IndexFungorumAPI.occurrences()`` is a no-op that returns an empty list."""

    def test_occurrences_returns_empty_list(self):
        """``IndexFungorumAPI.occurrences()`` must return ``[]`` for any input."""
        api = IndexFungorumAPI()
        assert api.occurrences("Amanita muscaria") == []

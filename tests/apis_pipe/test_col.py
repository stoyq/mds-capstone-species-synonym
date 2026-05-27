"""
Contract tests for ``scripts.apis_pipe.col.COLAPI``.

Tests make real HTTP calls to the ChecklistBank API; no authentication is required.
``COLAPI.occurrences()`` is a deliberate no-op and is covered by a standalone test.

Run from the project root::

    pytest tests/apis_pipe/test_col.py -v
"""

import pytest

from scripts.apis_pipe.col import COLAPI
from tests.apis_pipe.template_pipetests import PipeSynonymsTests


class TestCOLSynonyms(PipeSynonymsTests):
    """Contract tests for ``COLAPI.synonyms()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``COLAPI`` client.

        Returns
        -------
        COLAPI
            A ready-to-use ``COLAPI`` instance.
        """
        return COLAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in the Catalogue of Life.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in the Catalogue of Life but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Candelariella antennaria"``.
        """
        return "Candelariella antennaria"


class TestCOLNoOccurrences:
    """Verify that ``COLAPI.occurrences()`` is a no-op that returns an empty list."""

    def test_occurrences_returns_empty_list(self):
        """``COLAPI.occurrences()`` must return ``[]`` for any input."""
        api = COLAPI()
        assert api.occurrences("Amanita muscaria") == []

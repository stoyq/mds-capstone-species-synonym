"""
Contract tests for ``scripts.apis_pipe.gbif.GBIFAPI``.

Tests make real HTTP calls to the GBIF API; no authentication is required.

Run from the project root::

    pytest tests/apis_pipe/test_gbif.py -v
"""

import pytest

from scripts.apis_pipe.gbif import GBIFAPI
from tests.apis_pipe.template_pipetests import PipeOccurrencesTests, PipeSynonymsTests


class TestGBIFSynonyms(PipeSynonymsTests):
    """Contract tests for ``GBIFAPI.synonyms()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``GBIFAPI`` client.

        Returns
        -------
        GBIFAPI
            A ready-to-use ``GBIFAPI`` instance.
        """
        return GBIFAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in GBIF.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in GBIF but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Candelariella antennaria"``.
        """
        return "Candelariella antennaria"


class TestGBIFOccurrences(PipeOccurrencesTests):
    """Contract tests for ``GBIFAPI.occurrences()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``GBIFAPI`` client.

        Returns
        -------
        GBIFAPI
            A ready-to-use ``GBIFAPI`` instance.
        """
        return GBIFAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_occurrences(self):
        """
        Return a species name known to have occurrence records in GBIF.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

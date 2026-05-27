"""
Contract tests for ``scripts.apis_pipe.mushroomobs.MushroomObserverAPI``.

Tests make real HTTP calls to the Mushroom Observer API v2; no authentication
is required.

Run from the project root::

    pytest tests/apis_pipe/test_mushroomobs.py -v
"""

import pytest

from scripts.apis_pipe.mushroomobs import MushroomObserverAPI
from tests.apis_pipe.template_pipetests import PipeOccurrencesTests, PipeSynonymsTests


class TestMushroomObsSynonyms(PipeSynonymsTests):
    """Contract tests for ``MushroomObserverAPI.synonyms()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``MushroomObserverAPI`` client.

        Returns
        -------
        MushroomObserverAPI
            A ready-to-use ``MushroomObserverAPI`` instance.
        """
        return MushroomObserverAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in Mushroom Observer.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in Mushroom Observer but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Candelariella antennaria"``.
        """
        return "Candelariella antennaria"


class TestMushroomObsOccurrences(PipeOccurrencesTests):
    """Contract tests for ``MushroomObserverAPI.occurrences()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``MushroomObserverAPI`` client.

        Returns
        -------
        MushroomObserverAPI
            A ready-to-use ``MushroomObserverAPI`` instance.
        """
        return MushroomObserverAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_occurrences(self):
        """
        Return a species name known to have observation records in Mushroom Observer.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"

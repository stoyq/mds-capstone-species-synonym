"""
Contract tests for ``scripts.apis_pipe.symbiota.SymbiotaAPI``.

Because ``SymbiotaAPI`` is a generic client that accepts any Symbiota portal
URL, two concrete portal configurations are tested: MyCoPortal (fungi) and
the Bryophyte Portal (bryophytes). Each portal gets its own test class so
failures can be attributed to the correct endpoint.

Tests make real HTTP calls to the respective portals; no authentication is
required.

Run from the project root::

    pytest tests/apis_pipe/test_symbiota.py -v
"""

import pytest

from scripts.apis_pipe.symbiota import SymbiotaAPI
from tests.apis_pipe.template_pipetests import PipeSynonymsTests

_MYCOPORTAL_BASE = "https://mycoportal.org/portal"
_BRYOPHYTE_BASE = "https://bryophyteportal.org/portal"


class TestMyCoPortalSynonyms(PipeSynonymsTests):
    """Contract tests for ``SymbiotaAPI.synonyms()`` using the MyCoPortal endpoint."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return a ``SymbiotaAPI`` client configured for MyCoPortal.

        Returns
        -------
        SymbiotaAPI
            A ``SymbiotaAPI`` instance pointed at ``https://mycoportal.org/portal``.
        """
        return SymbiotaAPI(_MYCOPORTAL_BASE)

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in MyCoPortal.

        Returns
        -------
        str
            The binomial name ``"Gymnopus dryophilus"``.
        """
        return "Gymnopus dryophilus"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in MyCoPortal but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"


class TestBryophytePortalSynonyms(PipeSynonymsTests):
    """Contract tests for ``SymbiotaAPI.synonyms()`` using the Bryophyte Portal endpoint."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return a ``SymbiotaAPI`` client configured for the Bryophyte Portal.

        Returns
        -------
        SymbiotaAPI
            A ``SymbiotaAPI`` instance pointed at ``https://bryophyteportal.org/portal``.
        """
        return SymbiotaAPI(_BRYOPHYTE_BASE)

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have synonyms in the Bryophyte Portal.

        Returns
        -------
        str
            The binomial name ``"Marchantia polymorpha"``.
        """
        return "Marchantia polymorpha"

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist in the Bryophyte Portal but have no synonyms.

        Returns
        -------
        str
            The binomial name ``"Fissidens aphelotaxifolius"``.
        """
        return "Fissidens aphelotaxifolius"

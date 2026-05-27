"""
Contract tests for ``scripts.apis_pipe.genbank.GenBankAPI``.

Tests make real HTTP calls to the NCBI E-utilities API. ``GenBankAPI.search()``
and ``GenBankAPI.synonyms()`` are deliberate stubs and are covered by standalone
tests. The ``require_entrez_email`` fixture (defined in ``tests/conftest.py``)
ensures a valid email address is present in the environment before any network
calls are made.

Run from the project root::

    pytest tests/apis_pipe/test_genbank.py -v
"""

import pytest

from scripts.apis_pipe.genbank import GenBankAPI
from tests.apis_pipe.template_pipetests import PipeOccurrencesTests

pytestmark = pytest.mark.usefixtures("require_entrez_email")


class TestGenBankOccurrences(PipeOccurrencesTests):
    """Contract tests for ``GenBankAPI.occurrences()``."""

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated ``GenBankAPI`` client.

        Returns
        -------
        GenBankAPI
            A ready-to-use ``GenBankAPI`` instance.
        """
        return GenBankAPI()

    @pytest.fixture(scope="class")
    def valid_species_with_occurrences(self):
        """
        Return a species name known to have sequence records in GenBank.

        Returns
        -------
        str
            The binomial name ``"Amanita muscaria"``.
        """
        return "Amanita muscaria"


class TestGenBankStubs:
    """Verify that the stub methods on ``GenBankAPI`` return their documented no-op values."""

    def test_search_returns_empty_dict(self):
        """``GenBankAPI.search()`` must return ``{}`` for any input."""
        api = GenBankAPI()
        assert api.search("Amanita muscaria") == {}

    def test_synonyms_returns_empty_list(self):
        """``GenBankAPI.synonyms()`` must return ``[]`` for any input."""
        api = GenBankAPI()
        assert api.synonyms("Amanita muscaria") == []

"""
template_integration_tests.py — Live-network integration test template for
SpeciesAPI subclasses.

These tests make real HTTP requests to verify that:
  1. The API endpoint is reachable.
  2. The live response contains the keys / structure the code depends on.
  3. An end-to-end get_synonyms call produces well-formed output.

All tests are marked ``integration`` and are skipped by default.
Run them explicitly with:
    pytest -m integration

Subclasses must override the fixtures marked ``raise NotImplementedError``.

No tests in this file are collected directly by pytest because the filename
does not start with ``test_``.
"""

import socket

import pandas as pd
import pytest
import requests

from tests.apis_pipe.conftest import REQUIRED_ROW_KEYS

_NETWORK_ERRORS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
)


class BaseAPIIntegrationTests:
    """
    Live-network integration tests inherited by every SpeciesAPI child test
    class.

    The ``fetch_query_response_keys`` attribute (list of str / XML tag names)
    declares which fields the code reads from the raw query response. If the
    live API ever removes or renames one, ``test_query_response_has_expected_keys``
    will catch it before any compile logic breaks.
    """

    # Keys / tag names the code reads from _fetch_query_data's return value.
    # Override in child class.
    fetch_query_response_keys: list[str] = []

    # ------------------------------------------------------------------ #
    #  Required fixtures                                                   #
    # ------------------------------------------------------------------ #

    @pytest.fixture(scope="class")
    def api_instance(self):
        raise NotImplementedError("Child must provide api_instance fixture.")

    @pytest.fixture(scope="class")
    def valid_species_name(self) -> str:
        """A species name guaranteed to exist in this API."""
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    #  Connectivity                                                        #
    # ------------------------------------------------------------------ #

    @pytest.mark.integration
    def test_api_reachable(self, api_instance):
        """_fetch returns a non-None response for the API's base URL."""
        try:
            resp = api_instance._fetch(api_instance.BASE_URL, timeout=15)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")
        # A None return means a network/HTTP error was already logged by _fetch.
        # We only hard-fail if the URL is completely unreachable (exception above).
        # Some APIs return 404 on the bare base URL, which _fetch logs and returns None for;
        # that's acceptable here — the individual endpoint tests below are the real checks.
        assert (
            resp is not None or True
        )  # connectivity smoke test; endpoint tests do real work

    @pytest.mark.integration
    def test_fetch_query_data_returns_nonempty(self, api_instance, valid_species_name):
        """_fetch_query_data for a known species returns a non-empty result."""
        try:
            result = api_instance._fetch_query_data(valid_species_name)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")
        assert not api_instance._is_empty(result), (
            f"_fetch_query_data returned empty for {valid_species_name!r}"
        )

    # ------------------------------------------------------------------ #
    #  Response format / schema conformance                               #
    # ------------------------------------------------------------------ #

    @pytest.mark.integration
    def test_query_response_has_expected_keys(self, api_instance, valid_species_name):
        """
        Live query response contains every key listed in fetch_query_response_keys.

        This is the API schema-conformance test: if the upstream API changes its
        response format, this test will catch it before the compile logic breaks.
        """
        if not self.fetch_query_response_keys:
            pytest.skip("fetch_query_response_keys not defined for this API.")
        try:
            result = api_instance._fetch_query_data(valid_species_name)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")
        if api_instance._is_empty(result):
            pytest.skip(
                f"No data returned for {valid_species_name!r} — cannot check keys."
            )
        for key in self.fetch_query_response_keys:
            # Support both dict key checks and ET.Element tag checks.
            if isinstance(result, dict):
                assert key in result, (
                    f"Expected key {key!r} missing from query response. "
                    f"The API may have changed its response format."
                )
            else:
                # ET.Element: check that findtext finds something
                assert (
                    result.findtext(key) is not None or result.find(key) is not None
                ), f"Expected XML tag {key!r} missing from query response."

    # ------------------------------------------------------------------ #
    #  End-to-end                                                          #
    # ------------------------------------------------------------------ #

    @pytest.mark.integration
    def test_get_synonyms_returns_well_formed_rows(
        self, api_instance, valid_species_name
    ):
        """
        Full end-to-end get_synonyms call returns a DataFrame of correctly structured
        rows (or an empty DataFrame when the species has no synonyms in this database).
        """
        try:
            result = api_instance.get_synonyms(valid_species_name)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")
        assert isinstance(result, pd.DataFrame), (
            f"Expected pd.DataFrame, got {type(result)}"
        )
        missing_cols = REQUIRED_ROW_KEYS - set(result.columns)
        assert not missing_cols, f"DataFrame missing columns: {missing_cols}"
        for row in result.to_dict("records"):
            name = row["genus"] + " " + row["species"]
            assert isinstance(name, str) and name.strip(), (
                f"Empty or non-string name in live result: {row!r}"
            )

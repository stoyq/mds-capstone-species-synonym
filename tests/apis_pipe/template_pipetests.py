"""
Contract test base classes for apis_pipe API clients.

Provides two reusable base classes -- ``PipeSynonymsTests`` and
``PipeOccurrencesTests`` -- that enforce the output contracts for
``synonyms()`` and ``occurrences()`` respectively. Subclass either base
class, implement the required fixtures, and all contract tests are
inherited automatically.
"""

import pytest
import requests.exceptions

_NETWORK_ERRORS = (
    requests.exceptions.ConnectionError,
    requests.exceptions.Timeout,
)

_REQUIRED_SYNONYM_KEYS = {"canonicalName", "author", "date", "publishedIn", "url"}

_REQUIRED_OCCURRENCE_KEYS = {
    "scientificName",
    "eventDate",
    "decimalLatitude",
    "decimalLongitude",
    "verbatimLocality",
    "top_3_images",
    "source",
    "occurrenceID",
}


class PipeSynonymsTests:
    """
    Base class that enforces the output contract for ``synonyms()``.

    Every ``SpeciesAPI`` subclass whose ``synonyms()`` method is active
    must pass these tests. Subclasses must implement the three required
    fixtures below using ``scope="class"``. Results are cached at class
    scope so each distinct input triggers at most one network call per
    test session.
    """

    # ------------------------------------------------------------------
    # Required fixtures
    # ------------------------------------------------------------------

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated API client under test.

        Returns
        -------
        scripts.apis_pipe.base.SpeciesAPI
            A concrete ``SpeciesAPI`` instance whose ``synonyms()`` method
            is the subject of all tests in this class.

        Raises
        ------
        NotImplementedError
            Always raised in the base class; subclasses must override.
        """
        raise NotImplementedError("Subclass must provide the api fixture.")

    @pytest.fixture(scope="class")
    def valid_species_with_synonyms(self):
        """
        Return a species name known to have at least one synonym in the database.

        Returns
        -------
        str
            A canonical binomial name in the format ``"Genus species"``.

        Raises
        ------
        NotImplementedError
            Always raised in the base class; subclasses must override.
        """
        raise NotImplementedError

    @pytest.fixture(scope="class")
    def valid_species_no_synonyms(self):
        """
        Return a species name known to exist but have no synonyms in the database.

        Returns
        -------
        str
            A canonical binomial name in the format ``"Genus species"``.

        Raises
        ------
        NotImplementedError
            Always raised in the base class; subclasses must override.
        """
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Optional fixture
    # ------------------------------------------------------------------

    @pytest.fixture(scope="class")
    def nonexistent_species(self):
        """
        Return a name that does not exist in the API database.

        Returns
        -------
        str
            A fabricated binomial name that is not present in the database.
        """
        return "Aaaa bbbb"

    # ------------------------------------------------------------------
    # Cached results (one network call each per test class)
    # ------------------------------------------------------------------

    @pytest.fixture(scope="class")
    def _result_with_synonyms(self, api, valid_species_with_synonyms):
        """
        Call ``api.synonyms()`` with ``valid_species_with_synonyms`` and cache the result.

        Parameters
        ----------
        api : scripts.apis_pipe.base.SpeciesAPI
            The instantiated API client under test.
        valid_species_with_synonyms : str
            A species name known to have synonyms.

        Returns
        -------
        list[dict]
            The cached return value of ``api.synonyms(valid_species_with_synonyms)``.
        """
        try:
            return api.synonyms(valid_species_with_synonyms)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")

    @pytest.fixture(scope="class")
    def _result_no_synonyms(self, api, valid_species_no_synonyms):
        """
        Call ``api.synonyms()`` with ``valid_species_no_synonyms`` and cache the result.

        Parameters
        ----------
        api : scripts.apis_pipe.base.SpeciesAPI
            The instantiated API client under test.
        valid_species_no_synonyms : str
            A species name known to have no synonyms.

        Returns
        -------
        list[dict]
            The cached return value of ``api.synonyms(valid_species_no_synonyms)``.
        """
        try:
            return api.synonyms(valid_species_no_synonyms)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")

    @pytest.fixture(scope="class")
    def _result_nonexistent(self, api, nonexistent_species):
        """
        Call ``api.synonyms()`` with ``nonexistent_species`` and cache the result.

        Parameters
        ----------
        api : scripts.apis_pipe.base.SpeciesAPI
            The instantiated API client under test.
        nonexistent_species : str
            A fabricated name not present in the database.

        Returns
        -------
        list[dict]
            The cached return value of ``api.synonyms(nonexistent_species)``.
        """
        try:
            return api.synonyms(nonexistent_species)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")

    # ------------------------------------------------------------------
    # Return-type contract
    # ------------------------------------------------------------------

    def test_returns_list(self, _result_with_synonyms):
        """``synonyms()`` must return a list for a valid species name."""
        assert isinstance(_result_with_synonyms, list)

    def test_each_result_is_dict(self, _result_with_synonyms):
        """Every item in the list returned by ``synonyms()`` must be a dict."""
        for item in _result_with_synonyms:
            assert isinstance(item, dict), f"Item {item!r} is not a dict"

    def test_required_keys_present(self, _result_with_synonyms):
        """Every dict returned by ``synonyms()`` must contain the five required keys."""
        for item in _result_with_synonyms:
            missing = _REQUIRED_SYNONYM_KEYS - item.keys()
            assert not missing, (
                f"Dict {item!r} is missing required keys: {missing}"
            )

    def test_all_values_are_strings(self, _result_with_synonyms):
        """All values in each dict returned by ``synonyms()`` must be strings."""
        for item in _result_with_synonyms:
            for key in _REQUIRED_SYNONYM_KEYS:
                val = item.get(key)
                assert isinstance(val, str), (
                    f"Value for key {key!r} in {item!r} is {val!r}, expected str"
                )

    def test_canonical_name_is_nonempty(self, _result_with_synonyms):
        """The ``canonicalName`` field in each dict returned by ``synonyms()`` must be non-empty."""
        for item in _result_with_synonyms:
            assert item.get("canonicalName", "").strip(), (
                f"Empty canonicalName found in {item!r}"
            )

    # ------------------------------------------------------------------
    # Species with synonyms
    # ------------------------------------------------------------------

    def test_with_synonyms_returns_nonempty_list(
        self, _result_with_synonyms, valid_species_with_synonyms
    ):
        """``synonyms()`` must return at least one result for a species known to have synonyms."""
        assert len(_result_with_synonyms) > 0, (
            f"Expected results for {valid_species_with_synonyms!r} but got an empty list"
        )

    def test_no_duplicate_canonical_names(self, _result_with_synonyms):
        """No two dicts returned by ``synonyms()`` may share the same ``canonicalName`` value."""
        names = [item.get("canonicalName", "").strip().lower() for item in _result_with_synonyms]
        assert len(names) == len(set(names)), (
            "Duplicate canonicalName values found (case-insensitive)"
        )

    # ------------------------------------------------------------------
    # Species with no synonyms
    # ------------------------------------------------------------------

    def test_no_synonyms_returns_list(self, _result_no_synonyms):
        """``synonyms()`` must return a list for a species known to have no synonyms."""
        assert isinstance(_result_no_synonyms, list)

    # ------------------------------------------------------------------
    # Nonexistent species
    # ------------------------------------------------------------------

    def test_nonexistent_returns_empty_list(self, _result_nonexistent):
        """``synonyms()`` must return an empty list for a name not found in the database."""
        assert _result_nonexistent == [], (
            f"Expected [] for unknown species but got {_result_nonexistent!r}"
        )

    # ------------------------------------------------------------------
    # Empty and whitespace input (no network call required)
    # ------------------------------------------------------------------

    def test_empty_string_returns_empty_list_or_raises(self, api):
        """``synonyms()`` must return ``[]`` or raise ``ValueError`` for an empty string input."""
        try:
            result = api.synonyms("")
            assert result == [], f"Expected [] for empty input but got {result!r}"
        except (ValueError, _NETWORK_ERRORS):
            pass

    def test_whitespace_string_returns_empty_list_or_raises(self, api):
        """``synonyms()`` must return ``[]`` or raise ``ValueError`` for a whitespace-only input."""
        try:
            result = api.synonyms("   ")
            assert result == [], f"Expected [] for whitespace input but got {result!r}"
        except (ValueError, _NETWORK_ERRORS):
            pass


class PipeOccurrencesTests:
    """
    Base class that enforces the output contract for ``occurrences()``.

    Every ``SpeciesAPI`` subclass whose ``occurrences()`` method is active
    must pass these tests. Subclasses must implement the two required
    fixtures below using ``scope="class"``. Results are cached at class
    scope so each distinct input triggers at most one network call per
    test session.
    """

    # ------------------------------------------------------------------
    # Required fixtures
    # ------------------------------------------------------------------

    @pytest.fixture(scope="class")
    def api(self):
        """
        Return an instantiated API client under test.

        Returns
        -------
        scripts.apis_pipe.base.SpeciesAPI
            A concrete ``SpeciesAPI`` instance whose ``occurrences()`` method
            is the subject of all tests in this class.

        Raises
        ------
        NotImplementedError
            Always raised in the base class; subclasses must override.
        """
        raise NotImplementedError("Subclass must provide the api fixture.")

    @pytest.fixture(scope="class")
    def valid_species_with_occurrences(self):
        """
        Return a species name known to have occurrence records in the database.

        Returns
        -------
        str
            A canonical binomial name in the format ``"Genus species"``.

        Raises
        ------
        NotImplementedError
            Always raised in the base class; subclasses must override.
        """
        raise NotImplementedError

    # ------------------------------------------------------------------
    # Cached results
    # ------------------------------------------------------------------

    @pytest.fixture(scope="class")
    def _result_with_occurrences(self, api, valid_species_with_occurrences):
        """
        Call ``api.occurrences()`` with ``valid_species_with_occurrences`` and cache the result.

        Parameters
        ----------
        api : scripts.apis_pipe.base.SpeciesAPI
            The instantiated API client under test.
        valid_species_with_occurrences : str
            A species name known to have occurrence records.

        Returns
        -------
        list[dict]
            The cached return value of ``api.occurrences(valid_species_with_occurrences)``.
        """
        try:
            return api.occurrences(valid_species_with_occurrences)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")

    # ------------------------------------------------------------------
    # Return-type contract
    # ------------------------------------------------------------------

    def test_returns_list(self, _result_with_occurrences):
        """``occurrences()`` must return a list for a valid species name."""
        assert isinstance(_result_with_occurrences, list)

    def test_each_result_is_dict(self, _result_with_occurrences):
        """Every item in the list returned by ``occurrences()`` must be a dict."""
        for item in _result_with_occurrences:
            assert isinstance(item, dict), f"Item {item!r} is not a dict"

    def test_required_keys_present(self, _result_with_occurrences):
        """Every dict returned by ``occurrences()`` must contain all required Darwin Core keys."""
        for item in _result_with_occurrences:
            missing = _REQUIRED_OCCURRENCE_KEYS - item.keys()
            assert not missing, (
                f"Dict is missing required keys: {missing}"
            )

    def test_top_3_images_is_list(self, _result_with_occurrences):
        """The ``top_3_images`` field in each dict returned by ``occurrences()`` must be a list."""
        for item in _result_with_occurrences:
            assert isinstance(item.get("top_3_images"), list), (
                f"top_3_images is not a list in {item!r}"
            )

    def test_top_3_images_has_at_most_3_items(self, _result_with_occurrences):
        """The ``top_3_images`` list in each dict returned by ``occurrences()`` must contain at most 3 items."""
        for item in _result_with_occurrences:
            images = item.get("top_3_images", [])
            assert len(images) <= 3, (
                f"top_3_images has {len(images)} items, expected at most 3"
            )

    def test_top_3_images_contains_strings(self, _result_with_occurrences):
        """Every entry in the ``top_3_images`` list returned by ``occurrences()`` must be a non-empty string."""
        for item in _result_with_occurrences:
            for url in item.get("top_3_images", []):
                assert isinstance(url, str) and url.strip(), (
                    f"Image URL {url!r} is not a non-empty string"
                )

    # ------------------------------------------------------------------
    # Limit contract
    # ------------------------------------------------------------------

    def test_limit_is_respected(self, api, valid_species_with_occurrences):
        """``occurrences()`` must return no more records than the value passed as ``limit``."""
        limit = 5
        try:
            result = api.occurrences(valid_species_with_occurrences, limit=limit)
        except _NETWORK_ERRORS as e:
            pytest.skip(f"API unreachable: {e}")
        assert len(result) <= limit, (
            f"Expected at most {limit} records but got {len(result)}"
        )

    # ------------------------------------------------------------------
    # Empty and whitespace input (no network call required)
    # ------------------------------------------------------------------

    def test_empty_string_returns_empty_list_or_raises(self, api):
        """``occurrences()`` must return ``[]`` or raise ``ValueError`` for an empty string input."""
        try:
            result = api.occurrences("")
            assert result == [], f"Expected [] for empty input but got {result!r}"
        except (ValueError, _NETWORK_ERRORS):
            pass

    def test_whitespace_string_returns_empty_list_or_raises(self, api):
        """``occurrences()`` must return ``[]`` or raise ``ValueError`` for a whitespace-only input."""
        try:
            result = api.occurrences("   ")
            assert result == [], f"Expected [] for whitespace input but got {result!r}"
        except (ValueError, _NETWORK_ERRORS):
            pass

"""
template_unit_tests.py — Mocked unit test template for SpeciesAPI subclasses.

All tests use fixture data loaded from tests/apis_pipe/fixtures/<api_name>/.
Run generate_fixtures.py once to populate those files, then review them before
committing.

Mocking strategy
----------------
pytest-mock's ``mocker`` fixture is used to patch the three fetch methods on
the api_instance.  Rather than passing ``mocker`` and three mock-data fixtures
into every individual test, the template provides three scenario fixtures that
do all the wiring internally and return a ready-to-use patched api_instance:

    _patched_accepted    — fetch methods return accepted-scenario mock data
    _patched_synonym     — fetch methods return synonym-scenario mock data
    _patched_nonexistent — _fetch_query_data returns the nonexistent mock

Test methods that exercise the orchestration (get_synonyms) simply declare one
of those as a parameter:

    def test_something(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        assert isinstance(result, pd.DataFrame)

Tests that call compile methods directly (e.g. _compile_synonyms) take the
data fixture and the api_instance and need no patching at all.

Subclasses must:
  1. Override every fixture marked ``raise NotImplementedError``.
  2. Set class-level attributes (``supports_symmetric_search``,
     ``known_accepted_name``) as needed.
  3. Override ``empty_synonym_input`` / ``empty_search_term_input`` when the
     API uses ET.Element rather than list as compile input.

No tests in this file are collected directly by pytest because the filename
does not start with ``test_``.
"""

import pandas as pd
import pytest

from tests.apis_pipe.conftest import REQUIRED_ROW_KEYS


class BaseAPIUnitTests:
    """
    Mocked unit tests inherited by every SpeciesAPI child test class.

    Three fixture scenarios drive the tests:
      - ``accepted``    — species that is the accepted name in this API
      - ``synonym``     — species that is a synonym in this API
      - ``nonexistent`` — a name that does not exist ("Not species")

    An optional fourth scenario (``synonym_b``) is only used when
    ``supports_symmetric_search = True``.
    """

    # --- Class-level configuration (override in child) ---

    supports_symmetric_search: bool = False
    known_accepted_name: str = ""

    # ------------------------------------------------------------------ #
    #  Required fixtures — override in every child class                   #
    # ------------------------------------------------------------------ #

    @pytest.fixture
    def api_instance(self):
        raise NotImplementedError("Child must provide api_instance fixture.")

    # accepted scenario
    @pytest.fixture
    def mock_query_accepted(self):
        raise NotImplementedError

    @pytest.fixture
    def mock_synonym_data_accepted(self):
        raise NotImplementedError

    @pytest.fixture
    def mock_search_term_data_accepted(self):
        raise NotImplementedError

    # synonym scenario
    @pytest.fixture
    def mock_query_synonym(self):
        raise NotImplementedError

    @pytest.fixture
    def mock_synonym_data_synonym(self):
        raise NotImplementedError

    @pytest.fixture
    def mock_search_term_data_synonym(self):
        raise NotImplementedError

    # nonexistent scenario (only query is needed; pipeline short-circuits)
    @pytest.fixture
    def mock_query_nonexistent(self):
        raise NotImplementedError

    # ------------------------------------------------------------------ #
    #  Optional fixtures — override only when supports_symmetric_search    #
    # ------------------------------------------------------------------ #

    @pytest.fixture
    def mock_query_synonym_b(self):
        return None

    @pytest.fixture
    def mock_synonym_data_synonym_b(self):
        return None

    @pytest.fixture
    def mock_search_term_data_synonym_b(self):
        return None

    # ------------------------------------------------------------------ #
    #  Empty-input fixtures — override for ET.Element-based APIs           #
    # ------------------------------------------------------------------ #

    @pytest.fixture
    def empty_synonym_input(self):
        """Appropriate empty value for _compile_synonyms. Override for XML APIs."""
        return []

    @pytest.fixture
    def empty_search_term_input(self):
        """Appropriate empty value for _compile_synonym_search_term. Override if needed."""
        return []

    # ------------------------------------------------------------------ #
    #  Scenario fixtures — pre-patched api_instance per scenario           #
    #                                                                      #
    #  These use mocker.patch.object so the patching is automatically      #
    #  torn down after each test. Tests only need to declare one of these  #
    #  as a parameter instead of receiving mocker + 3 data fixtures.       #
    # ------------------------------------------------------------------ #

    @pytest.fixture
    def _patched_accepted(
        self,
        mocker,
        api_instance,
        mock_query_accepted,
        mock_synonym_data_accepted,
        mock_search_term_data_accepted,
    ):
        """api_instance with fetch methods wired to accepted-scenario mock data."""
        mocker.patch.object(
            api_instance, "_fetch_query_data", return_value=mock_query_accepted
        )
        mocker.patch.object(
            api_instance, "_fetch_synonym_data", return_value=mock_synonym_data_accepted
        )
        mocker.patch.object(
            api_instance,
            "_fetch_synonym_search_term_data",
            return_value=mock_search_term_data_accepted,
        )
        return api_instance

    @pytest.fixture
    def _patched_synonym(
        self,
        mocker,
        api_instance,
        mock_query_synonym,
        mock_synonym_data_synonym,
        mock_search_term_data_synonym,
    ):
        """api_instance with fetch methods wired to synonym-scenario mock data."""
        mocker.patch.object(
            api_instance, "_fetch_query_data", return_value=mock_query_synonym
        )
        mocker.patch.object(
            api_instance, "_fetch_synonym_data", return_value=mock_synonym_data_synonym
        )
        mocker.patch.object(
            api_instance,
            "_fetch_synonym_search_term_data",
            return_value=mock_search_term_data_synonym,
        )
        return api_instance

    @pytest.fixture
    def _patched_nonexistent(self, mocker, api_instance, mock_query_nonexistent):
        """api_instance with _fetch_query_data returning the nonexistent mock."""
        mocker.patch.object(
            api_instance, "_fetch_query_data", return_value=mock_query_nonexistent
        )
        return api_instance

    # ------------------------------------------------------------------ #
    #  get_synonyms orchestration — accepted scenario                      #
    # ------------------------------------------------------------------ #

    def test_get_synonyms_returns_dataframe_accepted(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        assert isinstance(result, pd.DataFrame), (
            f"Expected pd.DataFrame, got {type(result)}"
        )

    def test_get_synonyms_items_have_required_keys_accepted(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        missing = REQUIRED_ROW_KEYS - set(result.columns)
        assert not missing, f"DataFrame missing columns: {missing}"

    def test_get_synonyms_names_are_nonempty_strings_accepted(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        for row in result.to_dict("records"):
            assert isinstance(row["genus"], str) and row["genus"].strip(), (
                f"Empty or non-string genus: {row['genus']!r}"
            )
            assert isinstance(row["species"], str) and row["species"].strip(), (
                f"Empty or non-string species: {row['species']!r}"
            )

    def test_get_synonyms_no_duplicate_names_accepted(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        names = [
            (g.lower() + " " + s.lower())
            for g, s in zip(result["genus"], result["species"])
        ]
        assert len(names) == len(set(names)), "Duplicate names in get_synonyms output"

    def test_get_synonyms_no_infraspecific_names_accepted(self, _patched_accepted):
        result = _patched_accepted.get_synonyms("Amanita muscaria")
        for row in result.to_dict("records"):
            name = row["genus"] + " " + row["species"]
            assert not _patched_accepted._is_infraspecific(name), (
                f"Infraspecific name leaked into output: {name!r}"
            )

    # ------------------------------------------------------------------ #
    #  get_synonyms — nonexistent scenario                                 #
    # ------------------------------------------------------------------ #

    def test_get_synonyms_returns_empty_dataframe_for_nonexistent(
        self, _patched_nonexistent
    ):
        result = _patched_nonexistent.get_synonyms("Not species")
        assert isinstance(result, pd.DataFrame), (
            f"Expected pd.DataFrame, got {type(result)}"
        )
        assert result.empty, "Expected empty DataFrame for nonexistent species"

    # ------------------------------------------------------------------ #
    #  get_synonyms — synonym scenario: accepted name must appear          #
    # ------------------------------------------------------------------ #

    def test_get_synonyms_synonym_input_contains_accepted_name(self, _patched_synonym):
        if not self.known_accepted_name:
            pytest.skip("known_accepted_name not set on this test class.")
        result = _patched_synonym.get_synonyms("synonym")
        names = set(result["genus"] + " " + result["species"])
        assert self.known_accepted_name in names, (
            f"Expected accepted name {self.known_accepted_name!r} in results, got {names}"
        )

    # ------------------------------------------------------------------ #
    #  _compile_synonyms (call directly — no patching needed)              #
    # ------------------------------------------------------------------ #

    def test_compile_synonyms_returns_list(
        self, api_instance, mock_synonym_data_accepted
    ):
        assert isinstance(
            api_instance._compile_synonyms(mock_synonym_data_accepted), list
        )

    def test_compile_synonyms_items_have_required_keys(
        self, api_instance, mock_synonym_data_accepted
    ):
        for item in api_instance._compile_synonyms(mock_synonym_data_accepted):
            missing = REQUIRED_ROW_KEYS - item.keys()
            assert not missing, f"Synonym row missing keys: {missing}"

    def test_compile_synonyms_no_infraspecific(
        self, api_instance, mock_synonym_data_accepted
    ):
        for item in api_instance._compile_synonyms(mock_synonym_data_accepted):
            name = item["genus"] + " " + item["species"]
            assert not api_instance._is_infraspecific(name), (
                f"Infraspecific name in compiled synonyms: {name!r}"
            )

    def test_compile_synonyms_no_duplicates(
        self, api_instance, mock_synonym_data_accepted
    ):
        names = [
            (item["genus"].lower() + " " + item["species"].lower())
            for item in api_instance._compile_synonyms(mock_synonym_data_accepted)
        ]
        assert len(names) == len(set(names)), (
            "Duplicate names in _compile_synonyms output"
        )

    def test_compile_synonyms_empty_input_returns_empty(
        self, api_instance, empty_synonym_input
    ):
        assert api_instance._compile_synonyms(empty_synonym_input) == []

    # ------------------------------------------------------------------ #
    #  _compile_synonym_search_term (call directly — no patching needed)   #
    # ------------------------------------------------------------------ #

    def test_compile_search_term_returns_list(
        self, api_instance, mock_search_term_data_accepted
    ):
        assert isinstance(
            api_instance._compile_synonym_search_term(mock_search_term_data_accepted),
            list,
        )

    def test_compile_search_term_has_at_most_one_item(
        self, api_instance, mock_search_term_data_accepted
    ):
        result = api_instance._compile_synonym_search_term(
            mock_search_term_data_accepted
        )
        assert len(result) <= 1, f"Expected 0 or 1 items, got {len(result)}"

    def test_compile_search_term_item_has_required_keys(
        self, api_instance, mock_search_term_data_accepted
    ):
        for item in api_instance._compile_synonym_search_term(
            mock_search_term_data_accepted
        ):
            missing = REQUIRED_ROW_KEYS - item.keys()
            assert not missing, f"Search term row missing keys: {missing}"

    def test_compile_search_term_name_is_nonempty(
        self, api_instance, mock_search_term_data_accepted
    ):
        for item in api_instance._compile_synonym_search_term(
            mock_search_term_data_accepted
        ):
            genus = item["genus"]
            species = item["species"]
            assert isinstance(genus, str) and genus.strip(), (
                f"Empty genus in search term result: {item!r}"
            )
            assert isinstance(species, str) and species.strip(), (
                f"Empty species in search term result: {item!r}"
            )

    def test_compile_search_term_empty_input_returns_empty(
        self, api_instance, empty_search_term_input
    ):
        assert api_instance._compile_synonym_search_term(empty_search_term_input) == []

    def test_compile_search_term_synonym_input_returns_accepted_name(
        self, api_instance, mock_search_term_data_synonym
    ):
        if not self.known_accepted_name:
            pytest.skip("known_accepted_name not set on this test class.")
        names = {
            item["genus"] + " " + item["species"]
            for item in api_instance._compile_synonym_search_term(
                mock_search_term_data_synonym
            )
        }
        assert self.known_accepted_name in names, (
            f"Expected {self.known_accepted_name!r} in search term result, got {names}"
        )

    # ------------------------------------------------------------------ #
    #  Symmetry test                                                       #
    # ------------------------------------------------------------------ #

    def test_symmetric_search_returns_same_names(
        self,
        mocker,
        api_instance,
        mock_query_synonym,
        mock_synonym_data_synonym,
        mock_search_term_data_synonym,
        mock_query_synonym_b,
        mock_synonym_data_synonym_b,
        mock_search_term_data_synonym_b,
    ):
        if not self.supports_symmetric_search:
            pytest.skip("This API does not guarantee symmetric synonym search.")
        if any(
            f is None
            for f in (
                mock_query_synonym_b,
                mock_synonym_data_synonym_b,
                mock_search_term_data_synonym_b,
            )
        ):
            pytest.skip(
                "synonym_b fixtures not provided — fill in the species name and regenerate."
            )

        # Patch once, run for synonym_a, swap return values, run for synonym_b.
        q_mock = mocker.patch.object(api_instance, "_fetch_query_data")
        s_mock = mocker.patch.object(api_instance, "_fetch_synonym_data")
        st_mock = mocker.patch.object(api_instance, "_fetch_synonym_search_term_data")

        q_mock.return_value = mock_query_synonym
        s_mock.return_value = mock_synonym_data_synonym
        st_mock.return_value = mock_search_term_data_synonym
        result_a = api_instance.get_synonyms("synonym_a")

        q_mock.return_value = mock_query_synonym_b
        s_mock.return_value = mock_synonym_data_synonym_b
        st_mock.return_value = mock_search_term_data_synonym_b
        result_b = api_instance.get_synonyms("synonym_b")

        names_a = set(result_a["genus"] + " " + result_a["species"])
        names_b = set(result_b["genus"] + " " + result_b["species"])
        assert names_a == names_b, (
            f"Symmetric search mismatch.\n"
            f"Only in synonym_a result: {names_a - names_b}\n"
            f"Only in synonym_b result: {names_b - names_a}"
        )

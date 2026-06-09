"""
test_base.py — Unit tests for SpeciesAPI base class helper methods.

These tests target shared logic that lives on the base class itself
(_is_empty, _is_infraspecific, _format_row) using a minimal concrete stub.
No network calls are made.
"""

import xml.etree.ElementTree as ET

import pytest

from scripts.APIs_pipe.base import SpeciesAPI
from tests.APIs_pipe.conftest import REQUIRED_ROW_KEYS


# Minimal concrete subclass that satisfies all abstract requirements so that
# the base class helpers can be instantiated and tested directly.
class _StubAPI(SpeciesAPI):
    BASE_URL = "https://example.com"

    def _fetch_query_data(self, name):
        return {}

    def _fetch_synonym_data(self, raw_data):
        return []

    def _fetch_synonym_search_term_data(self, raw_data, synonym_data):
        return {}

    def _compile_synonyms(self, synonym_data):
        return []

    def _compile_synonym_search_term(self, synonym_search_term_data):
        return []


@pytest.fixture
def api():
    return _StubAPI()


# ------------------------------------------------------------------ #
#  _is_empty                                                           #
# ------------------------------------------------------------------ #


@pytest.mark.parametrize(
    "value",
    [
        {},
        [],
        "",
        None,
        ET.Element("empty"),  # element with no children
    ],
)
def test_is_empty_returns_true_for_empty_values(api, value):
    assert api._is_empty(value) is True


@pytest.mark.parametrize(
    "value",
    [
        {"key": "val"},
        ["item"],
        "text",
        0,  # falsy but not one of the empty sentinel types
    ],
)
def test_is_empty_returns_false_for_nonempty_values(api, value):
    assert api._is_empty(value) is False


def test_is_empty_element_with_children_is_not_empty(api):
    parent = ET.Element("root")
    ET.SubElement(parent, "child")
    assert api._is_empty(parent) is False


# ------------------------------------------------------------------ #
#  _is_infraspecific                                                   #
# ------------------------------------------------------------------ #


@pytest.mark.parametrize(
    "name",
    [
        "Amanita muscaria var. muscaria",
        "Amanita muscaria subsp. flavivolvata",
        "Amanita muscaria f. alba",
        "Amanita muscaria ssp. formosa",
        "Amanita muscaria fo. inzengae",
        "Amanita muscaria cv. test",
        "Amanita muscaria sect. Amanita",
    ],
)
def test_is_infraspecific_returns_true(api, name):
    assert api._is_infraspecific(name) is True


@pytest.mark.parametrize(
    "name",
    [
        "Amanita muscaria",
        "Quercus robur",
        "Boletus edulis",
    ],
)
def test_is_infraspecific_returns_false_for_binomials(api, name):
    assert api._is_infraspecific(name) is False


# ------------------------------------------------------------------ #
#  _format_row                                                         #
# ------------------------------------------------------------------ #


def test_format_row_contains_all_required_keys(api):
    row = api._format_row(name="Amanita muscaria")
    assert REQUIRED_ROW_KEYS.issubset(row.keys())


def test_format_row_name_is_set(api):
    row = api._format_row(name="Amanita muscaria")
    assert row["name"] == "Amanita muscaria"


def test_format_row_defaults_are_u(api):
    row = api._format_row(name="Amanita muscaria")
    assert row["author"] == "U"
    assert row["publication_year"] == "U"
    assert row["publication_name"] == "U"
    assert row["api_link"] == "U"


def test_format_row_explicit_values_override_defaults(api):
    row = api._format_row(
        name="Amanita muscaria",
        author="(L.) Lam.",
        publication_year="1783",
        publication_name="Encycl. Méth. Bot.",
        api_link="https://example.com/12345",
    )
    assert row["author"] == "(L.) Lam."
    assert row["publication_year"] == "1783"
    assert row["publication_name"] == "Encycl. Méth. Bot."
    assert row["api_link"] == "https://example.com/12345"


def test_format_row_none_values_stored_as_none(api):
    row = api._format_row(name="Amanita muscaria", author=None)
    assert row["author"] is None


# ------------------------------------------------------------------ #
#  BASE_URL enforcement                                                #
# ------------------------------------------------------------------ #


def test_subclass_without_base_url_raises_type_error():
    with pytest.raises(TypeError, match="BASE_URL"):

        class _NoBASE(SpeciesAPI):
            def _fetch_query_data(self, name):
                return {}

            def _fetch_synonym_data(self, raw_data):
                return []

            def _fetch_synonym_search_term_data(self, raw_data, synonym_data):
                return {}

            def _compile_synonyms(self, synonym_data):
                return []

            def _compile_synonym_search_term(self, data):
                return []

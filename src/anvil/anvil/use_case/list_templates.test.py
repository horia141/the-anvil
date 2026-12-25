"""Tests for listing the templates."""

from anvil.templates import DEFAULT_TEMPLATE
from anvil.use_case.list_templates import ListTemplatesUseCase


def test_it_has_all_templates_by_name() -> None:
    names = [template.name for template in ListTemplatesUseCase().execute()]
    assert DEFAULT_TEMPLATE in names
    assert names == sorted(names)

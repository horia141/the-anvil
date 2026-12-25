"""The use case for finding out what a new project can start from."""

from anvil.templates import Template, list_templates


class ListTemplatesUseCase:
    """Get the templates that a new project can start from."""

    def execute(self) -> list[Template]:
        """All templates, by name."""
        return list_templates()

"""The templates that new projects start from, in `templates`."""

import keyword
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

TEMPLATES_DIR = Path(__file__).resolve().parents[3] / "templates"
DEFAULT_TEMPLATE = "empty"

VERSION_PATTERN = re.compile(r"\d+\.\d+\.\d+")


class TemplateError(Exception):
    """Something is wrong with a template, in words meant for the user."""


@dataclass(frozen=True)
class Template:
    """A recipe for one type of application."""

    name: str
    description: str
    version: str
    # The folder with what a new project gets.
    files: Path


def list_templates() -> list[Template]:
    """All templates, by name."""
    return [
        load_template(folder)
        for folder in sorted(TEMPLATES_DIR.iterdir())
        if folder.is_dir()
    ]


def find_template(name: str) -> Template:
    """The template with this name."""
    templates = {template.name: template for template in list_templates()}
    if name not in templates:
        raise TemplateError(
            f"There is no template '{name}'. Templates: {', '.join(templates)}."
        )
    return templates[name]


def load_template(folder: Path) -> Template:
    """Read a template, and check that it is complete."""
    source = folder / "template.yaml"
    try:
        data = yaml.safe_load(source.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise TemplateError(f"Cannot read {source}: {error}") from None
    if not isinstance(data, dict):
        raise TemplateError(f"{source} has to have a name, description and version.")
    for key in ("name", "description", "version"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise TemplateError(f"The {key} in {source} is missing, or is not text.")
    if data["name"] != folder.name:
        raise TemplateError(f"The name in {source} has to be that of its folder.")
    if not VERSION_PATTERN.fullmatch(data["version"]):
        raise TemplateError(f"The version in {source} has to be like 1.2.3.")
    files = folder / "files"
    if not files.is_dir():
        raise TemplateError(f"There is no folder {files}.")
    return Template(data["name"], data["description"], data["version"], files)


def package_name(project: str) -> str:
    """The name of a project as that of a Python package, such as my_tool for My-Tool."""
    name = re.sub(r"[^a-z0-9]+", "_", project.lower()).strip("_")
    # Python finds its own modules first, so a package cannot have the name of one.
    taken = keyword.iskeyword(name) or name in {*sys.stdlib_module_names, "test"}
    return name if name.isidentifier() and not taken else f"app_{name}"


def copy_template(template: Template, project: Path) -> None:
    """Make a new folder for a project, with what the template has.

    Fills in `{{name}}`, and `{{package}}` for where only the name of a Python package will
    do. That goes for the names of files and folders too.

    Raises `FileExistsError` if there is something there already.
    """
    values = {"{{name}}": project.name, "{{package}}": package_name(project.name)}

    def copy(source: str, target: str) -> None:
        content = Path(source).read_bytes()
        for placeholder, value in values.items():
            content = content.replace(placeholder.encode(), value.encode())
        Path(target).write_bytes(content)
        shutil.copymode(source, target)

    shutil.copytree(
        template.files,
        project,
        copy_function=copy,
        ignore=shutil.ignore_patterns(".DS_Store"),
    )
    # The deepest first, so that the folders above are still where they were.
    for path in sorted(project.rglob("*"), reverse=True):
        name = path.name
        for placeholder, value in values.items():
            name = name.replace(placeholder, value)
        if name != path.name:
            path.rename(path.with_name(name))

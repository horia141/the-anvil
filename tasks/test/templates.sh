#!/usr/bin/env bash

#MISE description="Make a project from each template, and run its install, check, test and builds"

set -e -o pipefail

folder=$(mktemp -d)
trap 'rm -rf "$folder"' EXIT
# Only for what runs below. It leaves out what the user has mise trust.
export MISE_TRUSTED_CONFIG_PATHS="$folder"

python - "$folder" <<'PYTHON'
import sys
from pathlib import Path

from anvil.templates import copy_template, list_templates

for template in list_templates():
    copy_template(template, Path(sys.argv[1], f"try-{template.name}"))
PYTHON

for project in "$folder"/*; do
    echo "== $(basename "$project")"
    for task in install check test; do
        (cd "$project" && mise run "$task")
    done
    for build in "$project"/tasks/build/*.sh; do
        [[ -f "$build" ]] || continue  # Not every template has one.
        (cd "$project" && mise run "build:$(basename "$build" .sh)")
    done
done

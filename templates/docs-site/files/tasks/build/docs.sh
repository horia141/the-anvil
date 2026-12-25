#!/usr/bin/env bash

#MISE description="Build the site in .build-cache/docs. Broken links fail it"

set -e -o pipefail

mkdocs build --strict --clean --config-file src/docs/mkdocs.yml

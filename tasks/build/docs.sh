#!/usr/bin/env bash

#MISE description="Build the docs site in .build-cache/docs. Broken links fail it"

set -e -o pipefail

# Material's notice about MkDocs 2.0, which this site isn't on (it is pinned below 2).
export NO_MKDOCS_2_WARNING=true

mkdocs build --strict --clean --config-file src/docs/mkdocs.yml --site-dir ../../.build-cache/docs

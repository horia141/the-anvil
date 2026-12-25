#!/usr/bin/env bash

#MISE description="Serve the docs site on http://localhost:8000. Arguments go to mkdocs serve"

set -e -o pipefail

# Material's notice about MkDocs 2.0, which this site isn't on (it is pinned below 2).
export NO_MKDOCS_2_WARNING=true

exec mkdocs serve --livereload --config-file src/docs/mkdocs.yml "$@"

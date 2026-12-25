#!/usr/bin/env bash

#MISE description="Serve the site on http://localhost:8000. Arguments go to mkdocs serve"

set -e -o pipefail

exec mkdocs serve --livereload --config-file src/docs/mkdocs.yml "$@"

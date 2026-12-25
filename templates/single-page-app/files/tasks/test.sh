#!/usr/bin/env bash

#MISE description="Run the tests. Arguments go to vitest"

set -e -o pipefail

exec vitest run --root src/webui "$@"

#!/usr/bin/env bash

#MISE description="Run the tests. Arguments go to pytest"

set -e -o pipefail

exec pytest "$@"

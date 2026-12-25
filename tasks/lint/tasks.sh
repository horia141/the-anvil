#!/usr/bin/env bash

#MISE description="Lint the tasks"
#MISE sources=["tasks/**/*.sh", "templates/**/*.sh"]
#MISE outputs={ auto = true }

set -e -o pipefail

find tasks templates -name '*.sh' -print0 | xargs -0 shellcheck

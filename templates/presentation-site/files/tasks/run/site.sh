#!/usr/bin/env bash

#MISE description="Run the site on http://localhost:5173, and reload it on changes. Arguments go to react-router dev"

set -e -o pipefail

cd src/site
exec react-router dev "$@"

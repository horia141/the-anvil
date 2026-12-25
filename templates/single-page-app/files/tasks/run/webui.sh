#!/usr/bin/env bash

#MISE description="Run the application on http://localhost:5173, and reload it on changes. Arguments go to react-router dev"

set -e -o pipefail

cd src/webui
exec react-router dev "$@"

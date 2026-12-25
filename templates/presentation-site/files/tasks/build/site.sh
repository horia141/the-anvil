#!/usr/bin/env bash

#MISE description="Build the site in src/site/build/client, as plain files"

set -e -o pipefail

cd src/site
react-router build

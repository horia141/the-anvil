#!/usr/bin/env bash

#MISE description="Build the application in src/webui/build/client, as plain files"

set -e -o pipefail

cd src/webui
react-router build

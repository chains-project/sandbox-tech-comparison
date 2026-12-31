#!/bin/bash
# A Docker container without capabilities, with only this directory of the host, and Docker's usual network. Image: vm/setup.sh
exec docker run --rm --user "$(id -u):$(id -g)" --cap-drop ALL --security-opt no-new-privileges \
  -v "$PWD:$PWD" -w "$PWD" -e HOME="$HOME" agent "$@"

#!/bin/bash
# Claude Code's sandbox as a separate tool, with the settings beside this file: home hidden, this directory writable, one allowed host.
exec srt --settings "$(dirname "$(readlink -f "$0")")/sandbox-runtime.json" -- "$@"

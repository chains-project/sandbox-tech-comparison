#!/bin/bash
# The sandbox of Codex for the commands it runs, in its usual mode: read everything, write this directory and /tmp, no network.
exec codex sandbox -c 'sandbox_mode="workspace-write"' -- "$@"

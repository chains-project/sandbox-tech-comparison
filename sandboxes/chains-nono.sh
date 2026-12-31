#!/bin/bash
# nono with the `secure` profile of https://github.com/chains-project/chains-nono, checked out beside this repository.
exec "$(dirname "$(readlink -f "$0")")/../../chains-nono/chains-nono.py" -- "$@"

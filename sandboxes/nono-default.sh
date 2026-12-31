#!/bin/bash
# nono 0.84.0 as released, with its default profile and this directory.
exec "${NONO_RELEASE:-nono}" run --silent --allow "$PWD" --no-rollback -- "$@"

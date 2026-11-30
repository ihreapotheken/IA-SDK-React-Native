#!/usr/bin/env bash
# Prints the native build version YYYY.MM.DD.MIN (date + minutes-since-midnight),
# the same scheme the demo-app deploy uses (scripts/dev-env-setup.sh). Stable
# within a given minute so Android's mavenLocal publish + the wrapper's resolve agree.
set -euo pipefail
DATE="$(date +%Y.%m.%d)"
MIN="$(( 10#$(date +%H) * 60 + 10#$(date +%M) ))"  # 10# forces base-10 (avoids 09/08 octal errors)
echo "${DATE}.${MIN}"

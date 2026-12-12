#!/bin/sh
# Syntax-check the Webmin Docker module (docker/*.cgi, docker/*.pl).
#
# WebminCore is provided by Webmin itself and is not present in a bare
# checkout. `perl -c` only compiles, so stub it to keep this check
# hermetic and dependency-free.
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
stub="$(mktemp -d)"
trap 'rm -rf "$stub"' EXIT
mkdir -p "$stub"
printf 'package WebminCore;\nsub import {}\n1;\n' > "$stub/WebminCore.pm"
cd "$root/docker"
for f in *.cgi *.pl; do
  perl -I"$stub" -c "$f"
done

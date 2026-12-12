#!/bin/sh
# Build a Webmin module package (webmin-docker.wbm).
set -e
root="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$root/dist"
cd "$root"
tar czf dist/webmin-docker.wbm docker
echo "Built dist/webmin-docker.wbm"

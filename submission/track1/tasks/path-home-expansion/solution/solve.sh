#!/usr/bin/env bash
set -euo pipefail
solution_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace
git apply --check "$solution_dir/feature.patch"
git apply "$solution_dir/feature.patch"

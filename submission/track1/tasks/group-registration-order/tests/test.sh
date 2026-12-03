#!/usr/bin/env bash
set -euo pipefail
tests_dir="$(cd "$(dirname "$0")" && pwd)"
cd /workspace
exec python "$tests_dir/verifier.py"

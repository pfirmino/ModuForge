#!/usr/bin/env bash
set -euo pipefail
# Opt-in Unity Test Framework batch runner; do not run while same project is open in Editor.
project="${1:?project path}"; editor="${UNITY_EDITOR_BIN:?Set UNITY_EDITOR_BIN to Unity Editor executable}"; mode="${2:-editmode}"
case "$mode" in editmode|playmode) ;; *) echo 'mode must be editmode|playmode' >&2; exit 2;; esac
mkdir -p "$project/.artifacts/qa"
log="$project/.artifacts/qa/tests-${mode}.log"
xml="$project/.artifacts/qa/tests-${mode}.xml"
set +e
"$editor" -batchmode -nographics -projectPath "$project" -runTests -testPlatform "$mode" -testResults "$xml" -logFile "$log"
code=$?
set -e
node "$(dirname "$0")/test-result.mjs" "$xml" "$code" "$project/.artifacts/qa/tests-${mode}-report.json"

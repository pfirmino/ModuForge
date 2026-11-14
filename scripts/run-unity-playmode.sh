#!/usr/bin/env bash
set -euo pipefail
project="$(realpath "${1:?project directory}")"
mkdir -p "$project/.artifacts/qa"
xml="$project/.artifacts/qa/playmode-results.xml"
log="$project/.artifacts/qa/playmode-editor.log"
# Delete previous evidence: stale results must never pass.
rm -f "$xml"
if [[ -n "${UNITY_EDITOR_BIN:-}" ]]; then editor="$UNITY_EDITOR_BIN"; else
 editor="$(command -v unity-editor || true)"
fi
if [[ -z "$editor" ]]; then echo 'BLOCKED: set UNITY_EDITOR_BIN to your Unity Editor executable' >&2; exit 2; fi
set +e
"$editor" -batchmode -nographics -quit -projectPath "$project" -runTests -testPlatform PlayMode -testResults "$xml" -logFile "$log"
code=$?
set -e
if [[ $code -ne 0 || ! -s "$xml" ]]; then echo "BLOCKED/FAIL: Unity test runner exit=$code; inspect $log" >&2; exit 1; fi
printf 'Unity test XML: %s\n' "$xml"

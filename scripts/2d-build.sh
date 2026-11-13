#!/usr/bin/env bash
set -euo pipefail
# Opt-in Player build; Unity CLI build syntax varies, so require explicit CLI build args.
project="${1:?project root}"; shift
if [ "$#" -eq 0 ]; then echo 'usage: 2d-build.sh PROJECT <unity build arguments...> (verify unity build --help first)' >&2; exit 2; fi
mkdir -p "$project/.artifacts/qa"
set +e
unity build "$project" "$@" > "$project/.artifacts/qa/player-build.stdout" 2> "$project/.artifacts/qa/player-build.stderr"
code=$?
set -e
printf '{"status":"%s","exitCode":%d}\n' "$([ "$code" -eq 0 ] && echo 'REVIEW_REQUIRED' || echo FAIL)" "$code" > "$project/.artifacts/qa/player-build-report.json"
echo "Build exit=$code; inspect build verdict, artifact and logs before approving release."
exit "$code"

#!/usr/bin/env bash
set -euo pipefail
# Execute from a project directory. Use CLI's installed script-eval support.
project="${1:?project root}"; action="${2:?assemble|validate|compilation}"; cd "$project"
case "$action" in
 assemble) method='Deterministic2D.Entry.Assemble();' ;;
 validate) method='Deterministic2D.Entry.Validate();' ;;
 compilation) method='Deterministic2D.Entry.Compilation();' ;;
 *) echo 'unknown action' >&2; exit 2;;
esac
unity command script eval "$method"

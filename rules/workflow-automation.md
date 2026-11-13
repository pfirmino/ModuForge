# Lightweight workflow (opt-in)

`@unity-orchestrator` delegates Assembly → lightweight QA → defect-only repair → QA. Planning and Art are called only for actual gaps. No automatic idle restart. Stop at PASS (ready for approval), BLOCKED, 12 cycles, or 3 repeated identical failures. The orchestrator must not silently switch to full build/release checks. Persist only small state and concise issue report. No Python orchestrator.

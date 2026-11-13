# Fast Assembly-First Harness Update

This archive contains the **complete previous orchestrated harness** plus optimized agent/rule files. Install by merging the `opencode_harness/` contents into `~/.config/opencode/` (back up first). Do not overwrite customized local `opencode.json` without reviewing differences. Existing 10-file catalog, GDD, skills, Unity CLI integration and `.gitignore` are preserved.

## Use
1. Keep Brief→GDD and initial third-party catalog workflow as-is.
2. Select `@unity-orchestrator` and say: `Assemble milestone M1 in the specified scene using cataloged assets. Run lightweight assembly QA, repair reported issues and repeat until PASS or BLOCKED.`
3. The orchestrator uses `unity-implementation` and `unity-qa` only. Planning/Art are invoked only when necessary.
4. QA writes `.artifacts/qa/assembly-report.json` with exactly three checks: gameobjects, references, compilation. PASS means assembly structurally ready for approval.
5. **A full Player build is not part of assembly QA.** Request it separately before release or when desired; previous build validation tools remain available.

## Efficiency
- No re-inventory of unchanged catalog, no per-cycle comprehensive planning, no full build or PlayMode suite in the repair loop.
- Max 12 assembly cycles; stop on 3 repeated identical failures.
- Reports contain only actionable defects, no verbose logs.
- The TypeScript plugin is intentionally passive: no hidden idle loops, no injected repeated context.

## Limitations
Unity CLI syntax varies by installation. Agent must discover available commands; scene/ref checks require a connected Editor and may use Editor-side C# evaluation. Required references must be defined by milestone/recipe to avoid treating optional null fields as errors. Cannot certify runtime gameplay from structural checks.

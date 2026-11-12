---
description: Keep 65K-token model context bounded while ensuring exhaustive third-party catalog and reuse review coverage.
---

# Context Budget (65K)
- Deterministically enumerate all package files to disk; **10 file records maximum per JSON chunk**. Do not paste full inventories into model context.
- Read `manifest.json` for coverage; inspect one chunk at a time. Read full C# contents only for the current chunk, and only relevant non-C# assets. Persist analysis and reuse decisions before loading the next chunk.
- Every manifest chunk must be reviewed against GDD requirements, including non-code chunks. No sampling or early termination because a candidate was found.
- Use `.artifacts/third-party-catalog/reuse-review.json` as persistent progress. Resume from pending/stale chunks; never repeat all chunks solely to restore context.
- Keep requirement IDs and short descriptions in working context; summarize, don't paste full logs or Unity source trees.
- Use native OpenCode read/grep/glob and approved Bash/Python. JavaScript evaluators may not provide Node.js `require` or filesystem access.
- Do not scan Unity-generated Library/Temp/Obj. Do not skip explicitly listed package directories because their names contain `Packages`.
- The user manually selects agents; no automated agent orchestration or phase advancement.

- Follow `rules/context-compaction.md` for native auto-compaction and recovery; keep continuity artifacts short.

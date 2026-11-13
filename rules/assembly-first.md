# Assembly-first milestone execution (default)

For already cataloged projects: active milestone → relevant reuse entries → modify target Unity scene → lightweight QA → targeted repair. Do not rerun Brief→GDD or catalog unless inputs changed. Avoid new scripts unless existing prefabs/components cannot meet a specific requirement. Prefer direct scene wiring and minimal Unity CLI output.

**Assembly QA only:** required GameObjects/components; required serialized references/missing scripts; current compilation errors. PASS means *assembly structurally valid*, not runtime gameplay verified or Player built. Full Player build and gameplay testing are separate explicit release/verification tasks. Never claim those ran when they did not.

QA emits `.artifacts/qa/assembly-report.json` with short `issues[]`. Repair only reported issues and recheck. Max 12 cycles; stop after 3 unchanged failures or a genuine blocker. No mandatory multi-agent delegation except Assembly + QA. Do not repeat entire documents in prompts or reload whole catalog.

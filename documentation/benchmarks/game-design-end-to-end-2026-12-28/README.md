# Game-design implementation and verification — 2026-12-28

The approved kickoff from the 2026-12-27 acceptance attempt was reused in
the same OpenCode session. The fixture and original scope are documented
in the [initial failed attempt](../game-design-end-to-end-2026-12-27/).
All implementation requests ran unattended in the existing
ModuForgeM5Specialists project with local Qwen3. Each new run used an
unused scene destination, preserving preceding fixtures.

## Findings and corrections

- The old dispatcher inspected appended historical context as executable
  intent and incorrectly rejected the already-approved game. The router
  now passes the verified kickoff receipt and the typed approved decisions
  separately, validates the receipt, and dispatches the supported design
  workflow. Generic dispatch guards inspect only the actionable request.
- Router errors previously fell through to unconstrained model prose.
  The reporter now emits the authoritative error or workflow receipt.
- Reused the M4 side-view actor, physics, camera, pickup, hazard, exit,
  run and UI components. Added reusable activation prerequisites,
  configurable keyboard interaction/restart, nonstacking timed and
  occupancy movement modifiers, and named visual/HUD feedback. Existing
  modules retain their previous default behavior.
- The initial typed plan selected out-of-range values. Enumerated
  compatible layout slots and modifier choices and preserved the explicit
  three-second duration in the plan schema.
- The first implementation and saved checks passed, but the runtime
  probe stopped at the activation target. It was on layer 2, excluded
  from Unity's default raycast layer mask. An explicit interaction layer
  mask fixed the lookup. The next fresh run verified every requirement.
- Added distinct geometric world cues for modifier types and explicit
  verification of them along with the text feedback.

## Results

| Test | Result |
| --- | --- |
| First runtime run | Saved assembly passed; blocked at activation lookup |
| Fresh corrected run | 22/22 requirements, 59 saved checks, no runtime errors |
| Original 2D baseline | 44 saved checks and original Play Mode suite passed |
| Original 3D baseline | 38 saved checks and original Play Mode suite passed |
| Unapproved new session | Blocked before creating a scene |
| Final fresh run | 22/22 requirements, 59 saved checks, shape cues verified, no runtime errors |

The final local planner selected the compatible recipe and parameters.
Runtime measurements included actual synthetic keyboard input and physics
triggers. The independent probe repositioned only the runtime player to
isolate individual interaction scenarios; the saved scene and panel
hashes were unchanged after Play Mode. It verified movement and jump,
landing/change cues, blocked activation and exit, pickup and terminal
feedback, victory/failure/restart, timed boost and slow zone behavior,
HUD state and shape cues. The final run took 29.796 s, 870 observed
tokens and 35 recorded tool calls. Measured horizontal speeds were
4.63671827 baseline, 6.66583967 boosted and 2.42152 slowed units/s.

The final scene is Assets/Scenes/M7GameDesignAcceptanceFinal.unity.
The saved scene was opened for the owner's inspection after acceptance.
The automated acceptance covers the representative approved 2D game
design. Subjective game feel and broader game recipes require further
review; no arbitrary game design is automatically certified.

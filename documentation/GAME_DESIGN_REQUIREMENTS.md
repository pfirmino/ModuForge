# Mandatory game design foundations

Decision approved by the project owner on 2026-12-27. Applies to every
complete game and playable game prototype developed through ModuForge.
The framework uses a local Qwen3 game-design specialist before delegating
dependent game implementation to the other specialists.

## Required decisions

| Foundation | Description and acceptance expectation |
| --- | --- |
| Player | Identify the controlled avatar, vehicle, cursor or other player role and the intended experience. Verify that the player can perform the prescribed actions. |
| Goal | Define the overall purpose and desired end state of play. The player must be able to understand what they are trying to achieve. |
| Objectives and objects | Define concrete tasks, objectives, interaction targets and world objects that lead toward the goal. Their roles, state and completion must be observable. |
| Core loop and interactions | Specify the recurring action–response–decision loop, available actions, inputs, targets, conditions and state changes. Verify each action with actual runtime input and interaction checks. |
| Feedback | Every player action has an explicit, timely response, including blocked or invalid actions. Feedback may include visual state, UI, animation, sound, haptics or other suitable channels. Verify the response for each action. |
| Rules and challenge | Define constraints, meaningful decisions, risk, costs, barriers and difficulty appropriate to the game. Check the permitted and prohibited cases. |
| Outcomes | Define success, failure or session completion, restart/recovery and state transitions. Verify the appropriate reachable outcomes. |
| Progression and rewards | Define changes in challenge, skill mastery, resources, unlocks or accomplishments appropriate to the genre. Explain when a progression system is unnecessary. |
| Buffs | Consider positive modifiers. Specify triggers, affected values, magnitude, duration, stacking, expiry and feedback when used. State a rationale if inapplicable. |
| Debuffs | Consider negative modifiers. Specify triggers, affected values, magnitude, duration, stacking, removal and feedback when used. State a rationale if inapplicable. |
| Juice and game feel | Define the desired responsiveness, timing, animation, impact, sound, VFX and UI feedback. Effects should support useful information and feel. Verify timing and behavior in Play Mode and assess the subjective experience. |
| Accessibility | Define control scheme, readable feedback, input alternatives and relevant accessibility needs. Verify the applicable controls and feedback channels. |

All foundations require an explicit design decision. Buffs, debuffs,
progression systems, combat, lives, scores and similar mechanics are
genre-dependent. An explicit reason for omitting a mechanic is a valid
design decision. The player, goal, concrete objectives, interaction loop
and action feedback are required for every game in the framework.
The existing kickoff also requires dimension, camera perspective/controller,
genre/core loop and implementation-affecting variants.

## Implementation and review gate

1. The local Qwen3 design specialist helps the user develop a coherent,
   appropriately scoped game design and proposes missing requirements.
   The deterministic kickoff asks for missing design decisions before
   delegating full-game implementation.
2. The approved GDD defines traceable requirement IDs. Define target
   objects, acceptance conditions and the verification method before
   implementation. Map every declared player action to its input, target,
   outcome and feedback.
3. The orchestrator derives specialist tasks from that approved design,
   searches for reusable assets and verifies dependencies.
4. Validate the saved scene and references through existing Unity
   verification tools. For mechanics and feedback, collect focused Play
   Mode evidence of actual actions, state transitions, conditions,
   resulting cues, resource modifications and recovery. Use local Qwen-VL
   to review visible feedback where appropriate. Human evaluation is
   required for subjective game feel, creative quality and owner acceptance.
5. Report requirement-level passes, failures, missing checks and human
   review separately. A design document or a model's completion statement
   alone cannot establish gameplay acceptance.

Technical tasks within an existing game, isolated subsystem experiments
and research fixtures use their relevant approved design contract or
focused acceptance criteria. Starting a distinct game requires a new
foundation. Do not force game-specific systems into standalone props,
animation clips, test fixtures or other asset-only tasks.

## Initial framework implementation

The `unity-game-designer` specialist uses local Qwen3 and the
`game-design-fundamentals` skill. It can be called directly or through the
orchestrator using a request to draft, propose, review or refine a game
design or GDD. The kickoff controller now records the mandatory decisions,
requires matching interaction and feedback entries, and carries forward
incomplete kickoff decisions from previous route receipts in the
same OpenCode session.

The `unity_router_game_design_check` tool validates a structured design
contract and checks independently produced JSON evidence against its
predefined expected values. Each design category and each interaction
and feedback action must have an acceptance requirement. Missing evidence
remains pending; mismatched evidence fails; human review is reported
separately. Evidence-based implementation validation requires the declared
scene and receipts associated with it. It is the responsibility of the
independent Unity test workflow to produce meaningful measurement receipts
rather than generic success reports.

This is the initial reusable design and evidence gate. The next implementation
step is connecting the approved design contract to the per-game orchestrator
milestone plan and generating the necessary reusable runtime probes for
each concrete mechanic and feedback channel. An arbitrary new game cannot
be certified solely by a generic evidence parser. Full autonomous design
review and repair require further representative acceptance testing.

## Initial test evidence

The direct OpenCode kickoff for a new 2D platformer correctly returned the
missing foundation questions after a genre-recognition fix. The Qwen3
specialist ran through the orchestrator and generated a design proposal.
Its initial draft extraction failed matching action-feedback names and
later produced unstructured action strings. The controller now uses
bounded typed action extraction with exact input, target, success feedback
and blocked feedback fields. A fresh proposal passed structural coverage.
This demonstrates local design reasoning and the completeness gate;
creative quality and the final game implementation remain subject to
approved design criteria and real gameplay verification.

The regression suite verifies incomplete and complete kickoff, per-action
feedback coverage, blocked continuation, existing-asset scope and evidence
coverage with both passing and failing fixture receipts. See
[initial game-design evidence](benchmarks/game-design-foundation-2026-12-27/).

## Representative end-to-end acceptance — 2026-12-28

The approved design receipt now travels separately from conversational
context and is revalidated before implementation. The application
reports the actual guarded workflow receipt for both passes and errors.
The local planner selects a bounded compatible 2D side-view recipe and
configures reusable activation, movement modifier, action input, and
feedback modules. Each approved foundation and action is mapped to an
independent runtime observation before scene assembly.

The successful final fresh run passed all 22 runtime design requirements
and 59 saved checks, including real keyboard input, physics interactions,
timed boost expiry, zone slowdown removal, blocked actions, victory,
failure, restart, HUD feedback and shape cues. Both original 2D and 3D
baseline suites passed, and a new session without approval was blocked
before writes. The runtime tests isolated scenarios by repositioning the
runtime actor; saved scene and panel assets were unchanged by verification.

See the complete [acceptance and failure history](benchmarks/game-design-end-to-end-2026-12-28/).
This confirms the representative supported design workflow; wider game
types and subjective game feel remain subject to their own requirements
and validation.

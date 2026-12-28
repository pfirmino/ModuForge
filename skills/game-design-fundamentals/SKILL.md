---
name: game-design-fundamentals
description: Establish mandatory game-design foundations and observable behavioral acceptance requirements for Unity game briefs.
---

For every complete game or playable prototype, establish the player role,
goal, concrete objectives and interaction objects, player actions and
inputs, feedback per action, rules and challenge, success/failure/retry,
progression and rewards, buffs and debuffs, juice/game feel, and accessibility.
Also collect the dimension, camera perspective/controller, genre/core loop
and game variants. The player may be an avatar, a cursor, a vehicle or
another control role. Keep the scope appropriate to the first playable loop.

Distinguish deliberate player actions from automatic game events, status
changes and passive triggers. Buff and debuff feedback belongs to the
status event unless the player actively triggers it. Keep input bindings
consistent with the chosen input device.

Each action must have an explicit response. Include immediate confirmation,
state changes, impacts, feedback for blocked actions, and readable
success/failure. Choose feedback channels appropriate to the platform and
accessibility needs. Juice should support readability, timing and impact.
Avoid gratuitous effects that obscure gameplay.

For buffs and debuffs, specify triggers, magnitude, duration, stacking,
expiry and feedback where applicable. If a mechanic is unnecessary,
record an explicit rationale. Do the same for progression or feedback
channels that do not fit the game. Never add a combat system to a game
whose genre does not require one.

Use labeled kickoff decisions. Map inputs and interaction targets using
`Interactions: Action -> input and target; ...` and responses using
`Feedback: Action -> response; ...`. Action names must match. Provide
a unique requirement ID, category, observable criterion and verification
method for each fundamental. Provide an interaction and feedback requirement
for every declared action.

A design-check contract has an `answers` object (keys: player, goal,
objectives, interactions, feedback, rules, outcomes, progression, buffs,
debuffs, juice, accessibility), an optional declared scene and
`requirements` array. Each requirement contains `id`, `category`,
`criterion`, `method` (saved, runtime, visual or human), and an `action`
for interaction and feedback requirements. Automated checks specify
`checks` as a list of JSON pointers and expected values, for example
`{"pointer":"/runtime/passed","equals":true}` alongside checks for the
actual measured behavior. Approve the contract before implementation;
the independent Unity verifier must produce the actual receipts.
The design checker accepts a mapping from requirement ID to receipt path.
A structural design check never substitutes for Play Mode behavior,
observed visual feedback or human assessment of game feel.

Design the smallest playable loop first. Keep success and failure conditions
coherent with the actual first-playable scope; avoid arbitrary level counts,
quotas or feedback requirements that conflict with the genre.

Use local Qwen3 to reason about design tradeoffs and suggest options.
Ask only material questions. Obtain confirmation before adopting
unrequested mechanics or expanding the first playable scope. Do not
change game assets as part of design reasoning.

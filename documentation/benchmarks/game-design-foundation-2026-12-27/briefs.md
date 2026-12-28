# Initial game-design framework checks

The tests used local OpenCode/Qwen3 in the designated Unity project and did
not request scene or source changes.

Kickoff test:

> Create a new 2D platformer game.

The first attempt exposed a recognition gap for genre-qualified game briefs.
The corrected route asked for all missing mandatory foundations and
stopped before Unity work.

Design proposal test:

> Propose a game design brief for a small 2D side-view single-player puzzle platformer about a courier restoring power to a station. Give me an appropriate core loop, game design fundamentals, including action feedback, buffs, debuffs, juice and observable acceptance criteria. Treat all invented mechanics as proposals awaiting approval. This is design only.

The local specialist produced a proposal, but the first draft extraction
left a feedback entry without a corresponding action. Another run used
unstructured action strings. The controller subsequently extracted named
action records with separate inputs, targets, successful responses and
blocked responses, and deterministically matched them to feedback entries.
The last draft passed structural foundation coverage. The proposal still
requires game-design judgment and the user's approval; gameplay was not
implemented or certified. General skills now also distinguish passive
status events from deliberate player actions.

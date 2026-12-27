# Automatic runtime correction

Both runs used the same explicit brief in the existing ModuForgeM5Specialists Unity project.

> Repair the integrated follow workflow in the existing scene Assets/Scenes/M6FollowDemoRepeat2.unity. The brown quadruped dog prototype M6Dog starts at (0, 0, 0), the cube FollowTarget is at (4, 0, 0), and the existing C# script Assets/Scripts/M6/M6FollowTargetRepeat2.cs has serialized GameObject field target wired to FollowTarget. Verify saved references and actual movement toward the target at 2 meters per second, stopping 0.75 meters away in Play Mode. If runtime verification fails, have the programmer diagnose the measured failure and correct only that existing script, compile and retest automatically. Preserve the scene, prefab, metadata, and other assets.

First attempt: 144.931 s, 27,935 observed tokens. The local coder edited and compiled the source but still snapped to the target. The verifier rejected it.

Second attempt: 54.530 s, 23,900 observed tokens. The initial probe reproduced zero separation. The local coder corrected the behavior after the harness strengthened the general stopping-radius and position-assignment invariants. The live import, saved binding and retest all passed. Final speed was 2 m/s and separation exactly 0.75 m. Each attempt ran unattended; framework edits occurred between attempts.

## mixed-final

> "\"\\"\\\"\\\\"Create a new 3D scene Assets/Scenes/M6MixedAcceptanceFinal.unity in one unattended mixed-specialist workflow. Discover or create a recognizable brown quadruped dog graybox prototype named M6Dog at (0, 0, 0) with one head, dark eyes, four legs, ears and tail. Add stationary cube FollowTarget at (4, 0, 0). Create script Assets/Scripts/M6/M6MixedFollowFinal.cs to follow that GameObject at 2 meters per second and stop 0.75 meters away, expose tunable values, attach and wire the serialized GameObject field target. Add primitive cube EffectProp at (-2, 0, 0) with a blue #3366FF material and a burst of 20 yellow #FFFF00 particles. Add primitive cube PulseProp at (0, 0, 2) with a green #00FF00 pulsing shader. Add primitive sphere MotionProp at (-1, 0, 2) with a looping vertical animation rising 1 meter over 2 seconds. Add a looping existing sound effect from Casual Game Sounds U6 at volume 0.3 to EffectProp through the SFX mixer group. Add the packaged run HUD named RunHUD with a pickup goal of 3. Verify the saved scene and each specialist behavior in Play Mode and the actual follower movement and stopping distance. Preserve all other assets and scenes.\\\\"\\\"\\"\""

Exact router input is preserved in the matching result receipt.

## mixed-final-repeat

> "\"\\"\\\"\\\\"Create a new 3D scene Assets/Scenes/M6MixedAcceptanceFinalRepeat.unity in one unattended mixed-specialist workflow. Discover or create a recognizable brown quadruped dog graybox prototype named M6Dog at (0, 0, 0) with one head, dark eyes, four legs, ears and tail. Add stationary cube FollowTarget at (4, 0, 0). Create script Assets/Scripts/M6/M6MixedFollowFinalRepeat.cs to follow that GameObject at 2 meters per second and stop 0.75 meters away, expose tunable values, attach and wire the serialized GameObject field target. Add primitive cube EffectProp at (-2, 0, 0) with a blue #3366FF material and a burst of 20 yellow #FFFF00 particles. Add primitive cube PulseProp at (0, 0, 2) with a green #00FF00 pulsing shader. Add primitive sphere MotionProp at (-1, 0, 2) with a looping vertical animation rising 1 meter over 2 seconds. Add a looping existing sound effect from Casual Game Sounds U6 at volume 0.3 to EffectProp through the SFX mixer group. Add the packaged run HUD named RunHUD with a pickup goal of 3. Verify the saved scene and each specialist behavior in Play Mode and the actual follower movement and stopping distance. Preserve all other assets and scenes.\\\\"\\\"\\"\""

Exact router input is preserved in the matching result receipt.

## Contention test

A separate process intentionally held the shared workflow lock before launching
one local OpenCode brief using the mixed acceptance task and destinations
Assets/Scenes/M6LockedProbe.unity and Assets/Scripts/M6/M6LockedProbe.cs.
The orchestrator returned the verified lock blocker, and the harness test
confirmed neither output path existed before or after the request.

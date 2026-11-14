# Real gameplay acceptance tests

Copy `WallRunAcceptanceTests.cs` to `Assets/Tests/PlayMode/` and create a Unity Test Framework PlayMode test assembly definition if needed. This file is intentionally INCONCLUSIVE until adapted to the actual player controller, real input bindings, wall collision and wall-run movement. Do not bypass the inconclusive assertions. Test forward-only input with Up/W explicitly held at zero, and a no-wall negative case. Unity's Test Runner XML is required by the milestone gate.

// TEMPLATE ONLY. Adapt to the actual player prefab, movement component, and Input System.
// The default tests intentionally cannot pass: do not replace with empty asserts.
#if UNITY_INCLUDE_TESTS
using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;
public class WallRunAcceptanceTests {
    [UnityTest] public IEnumerator ForwardOnlyWallRunClimbsWithoutUp() {
        // Arrange: spawn real player and vertical wall in a test scene.
        // Grounded=false; wall contact=true; set FORWARD=1, UP/W=0 for entire test.
        // Assert contact, input channels, and positive vertical displacement over multiple frames.
        Assert.Inconclusive("Connect this acceptance test to the real player input/controller; never auto-pass.");
        yield break;
    }
    [UnityTest] public IEnumerator ForwardWithoutWallDoesNotWallClimb() {
        // Arrange: same real player, airborne, no wall contact; FORWARD=1, UP/W=0.
        // Assert no wall-run state / sustained wall-climb motion.
        Assert.Inconclusive("Connect negative control to the real player/controller; never auto-pass.");
        yield break;
    }
}
#endif

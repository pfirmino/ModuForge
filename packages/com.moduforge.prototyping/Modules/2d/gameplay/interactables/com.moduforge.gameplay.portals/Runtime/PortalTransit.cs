using UnityEngine;

namespace ModuForge.Gameplay.Portals
{
    [DisallowMultipleComponent]
    public sealed class PortalTransit : MonoBehaviour
    {
        private const float MinimumCooldownSeconds = 0.1f;
        private double nextAllowedTime = double.NegativeInfinity;

        internal bool TryBegin(float cooldownSeconds)
        {
            if (!isActiveAndEnabled || Time.fixedTimeAsDouble < nextAllowedTime) return false;
            nextAllowedTime = Time.fixedTimeAsDouble + Mathf.Max(MinimumCooldownSeconds, cooldownSeconds);
            return true;
        }
    }
}

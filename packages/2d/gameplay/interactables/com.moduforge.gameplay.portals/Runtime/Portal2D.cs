using UnityEngine;

namespace ModuForge.Gameplay.Portals
{
    [DisallowMultipleComponent]
    public sealed class Portal2D : MonoBehaviour
    {
        [SerializeField] private Transform arrival;
        [SerializeField] private LayerMask acceptedLayers = ~0;
        [SerializeField, Min(0.1f), Tooltip("Minimum seconds before this traveller can use another portal.")]
        private float cooldown = 0.25f;
        [SerializeField] private bool preserveVelocity = true;

        private void OnTriggerEnter2D(Collider2D other)
        {
            if (!isActiveAndEnabled || arrival == null || other == null) return;
            var body = other.attachedRigidbody;
            if (body == null || body.bodyType == RigidbodyType2D.Static ||
                (acceptedLayers.value & (1 << body.gameObject.layer)) == 0) return;
            var transit = body.GetComponent<PortalTransit>();
            if (transit == null || !transit.TryBegin(cooldown)) return;
            body.position = arrival.position;
            if (!preserveVelocity)
            {
                body.linearVelocity = Vector2.zero;
                body.angularVelocity = 0f;
            }
        }
    }
}

using UnityEngine;

namespace ModuForge.Gameplay.Portals
{
    [DisallowMultipleComponent]
    public sealed class Portal3D : MonoBehaviour
    {
        [SerializeField] private Transform arrival;
        [SerializeField] private LayerMask acceptedLayers = ~0;
        [SerializeField, Min(0.1f), Tooltip("Minimum seconds before this traveller can use another portal.")]
        private float cooldown = 0.25f;
        [SerializeField] private bool preserveVelocity = true;

        private void OnTriggerEnter(Collider other)
        {
            if (!isActiveAndEnabled || arrival == null || other == null) return;
            var body = other.attachedRigidbody;
            var controller = body == null ? other.GetComponentInParent<CharacterController>() : null;
            var traveller = body != null ? body.gameObject : controller != null ? controller.gameObject : null;
            if (traveller == null || (acceptedLayers.value & (1 << traveller.layer)) == 0) return;
            var transit = traveller.GetComponent<PortalTransit>();
            if (transit == null || !transit.TryBegin(cooldown)) return;
            if (controller != null)
            {
                bool wasEnabled = controller.enabled;
                controller.enabled = false;
                controller.transform.position = arrival.position;
                controller.enabled = wasEnabled;
                return;
            }
            body.position = arrival.position;
            if (!preserveVelocity && !body.isKinematic)
            {
                body.linearVelocity = Vector3.zero;
                body.angularVelocity = Vector3.zero;
            }
        }
    }
}

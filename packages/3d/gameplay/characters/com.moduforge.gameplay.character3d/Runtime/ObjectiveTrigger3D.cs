using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character3D
{
    [RequireComponent(typeof(PrototypeObjective))]
    public sealed class ObjectiveTrigger3D : MonoBehaviour
    {
        private PrototypeObjective objective;
        private void Awake() => objective = GetComponent<PrototypeObjective>();
        private void OnTriggerEnter(Collider other) => Interact(other);
        private void OnTriggerStay(Collider other) => Interact(other);

        private void Interact(Collider other)
        {
            if (isActiveAndEnabled) objective.TryInteract(other.GetComponentInParent<PrototypeActor>());
        }
    }
}

using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(PrototypeObjective))]
    public sealed class ObjectiveTrigger2D : MonoBehaviour
    {
        private PrototypeObjective objective;
        private void Awake() => objective = GetComponent<PrototypeObjective>();
        private void OnTriggerEnter2D(Collider2D other) => Interact(other);
        private void OnTriggerStay2D(Collider2D other) => Interact(other);

        private void Interact(Collider2D other)
        {
            if (isActiveAndEnabled) objective.TryInteract(other.GetComponentInParent<PrototypeActor>());
        }
    }
}

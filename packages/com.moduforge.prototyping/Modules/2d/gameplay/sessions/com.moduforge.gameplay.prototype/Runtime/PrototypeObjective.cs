using UnityEngine;
using UnityEngine.Events;

namespace ModuForge.Gameplay.Prototype
{
    public enum ObjectiveKind { Pickup, Hazard, Exit, Activation }

    [DisallowMultipleComponent]
    public sealed class PrototypeObjective : MonoBehaviour
    {
        [SerializeField] private PrototypeRun run;
        [SerializeField] private ObjectiveKind kind;
        [SerializeField] private GameObject pickupVisual;
        [SerializeField] private UnityEvent accepted = new UnityEvent();

        private bool collected;
        public ObjectiveKind Kind => kind;
        public bool Completed => collected;

        public bool TryInteract(PrototypeActor actor)
        {
            if (!isActiveAndEnabled || actor == null || run == null || actor.Run != run)
                return false;

            bool applied = kind switch
            {
                ObjectiveKind.Pickup => !collected && run.Collect(),
                ObjectiveKind.Hazard => run.Fail(),
                ObjectiveKind.Exit => run.TryExit(),
                ObjectiveKind.Activation => !collected && run.TryActivate(),
                _ => false
            };
            if (!applied) return false;
            if (kind == ObjectiveKind.Activation) collected = true;
            if (kind == ObjectiveKind.Pickup)
            {
                collected = true;
                if (pickupVisual != null && pickupVisual != gameObject)
                    pickupVisual.SetActive(false);
            }
            accepted.Invoke();
            return true;
        }

        private void OnEnable()
        {
            if (run != null) run.ResetRequested += ResetPickup;
        }

        private void OnDisable()
        {
            if (run != null) run.ResetRequested -= ResetPickup;
        }

        private void ResetPickup()
        {
            collected = false;
            if (kind == ObjectiveKind.Pickup && pickupVisual != null && pickupVisual != gameObject)
                pickupVisual.SetActive(true);
        }
    }
}

using UnityEngine;

namespace ModuForge.Gameplay.Prototype
{
    public abstract class PrototypeActor : MonoBehaviour
    {
        [SerializeField] private PrototypeRun run;
        [SerializeField] private Transform spawnPoint;

        private Vector3 initialPosition;
        private Quaternion initialRotation;

        public PrototypeRun Run => run;
        protected bool CanMove => isActiveAndEnabled && run != null && run.Phase == RunPhase.Playing;

        protected virtual void Awake()
        {
            initialPosition = transform.position;
            initialRotation = transform.rotation;
        }

        protected void OnEnable()
        {
            if (run != null) run.ResetRequested += ResetToSpawn;
        }

        protected void OnDisable()
        {
            if (run != null) run.ResetRequested -= ResetToSpawn;
            SubmitMovement(Vector2.zero);
        }

        public abstract void SubmitMovement(Vector2 input);
        public abstract void RequestJump();
        protected abstract void ResetBody(Vector3 position, Quaternion rotation);

        private void ResetToSpawn()
        {
            SubmitMovement(Vector2.zero);
            ResetBody(spawnPoint == null ? initialPosition : spawnPoint.position,
                spawnPoint == null ? initialRotation : spawnPoint.rotation);
        }
    }
}

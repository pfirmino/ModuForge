using ModuForge.Gameplay.Prototype;
using UnityEngine;
using UnityEngine.InputSystem;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(SideViewActor), typeof(Rigidbody2D))]
    public sealed class PrototypeActionInput2D : MonoBehaviour
    {
        [SerializeField, Min(0.1f)] private float interactionRadius = 1.2f;
        [SerializeField] private LayerMask interactionLayers = ~0;
        [SerializeField] private string interactionBinding = "<Keyboard>/e";
        [SerializeField] private string restartBinding = "<Keyboard>/r";
        [SerializeField] private Transform groundProbe;
        [SerializeField] private LayerMask groundLayers = 1;

        private SideViewActor actor;
        private InputAction interact;
        private InputAction restart;
        private bool airborne;

        private void Awake()
        {
            actor = GetComponent<SideViewActor>();
            interact = new InputAction(binding: interactionBinding);
            restart = new InputAction(binding: restartBinding);
        }

        private void OnEnable() { interact.Enable(); restart.Enable(); }
        private void OnDisable() { interact.Disable(); restart.Disable(); }
        private void OnDestroy() { interact.Dispose(); restart.Dispose(); }

        private void Update()
        {
            var run = actor.Run;
            if (run == null) return;
            if (restart.WasPressedThisFrame() && run.Phase != RunPhase.Playing)
            {
                run.Restart();
                airborne = false;
                return;
            }
            if (run.Phase != RunPhase.Playing) { airborne = false; return; }
            if (groundProbe != null)
            {
                bool grounded = Physics2D.OverlapCircle(groundProbe.position, 0.10f, groundLayers) != null;
                if (grounded && airborne) run.ReportFeedback("Landed");
                airborne = !grounded;
            }
            if (!interact.WasPressedThisFrame()) return;
            PrototypeObjective nearest = null;
            float distance = float.MaxValue;
            foreach (var hit in Physics2D.OverlapCircleAll(transform.position, interactionRadius, interactionLayers))
            {
                var candidate = hit.GetComponentInParent<PrototypeObjective>();
                if (candidate == null || candidate.Kind != ObjectiveKind.Activation) continue;
                float candidateDistance = (candidate.transform.position - transform.position).sqrMagnitude;
                if (candidateDistance < distance) { nearest = candidate; distance = candidateDistance; }
            }
            if (nearest == null) run.ReportFeedback("No interaction target");
            else if (nearest.Completed) run.ReportFeedback("Already activated");
            else nearest.TryInteract(actor);
        }
    }
}

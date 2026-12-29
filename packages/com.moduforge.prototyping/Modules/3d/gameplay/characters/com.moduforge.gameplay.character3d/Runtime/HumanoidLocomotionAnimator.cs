using UnityEngine;

namespace ModuForge.Gameplay.Character3D
{
    [RequireComponent(typeof(CharacterController))]
    public sealed class HumanoidLocomotionAnimator : MonoBehaviour
    {
        private static readonly int SpeedParameter = Animator.StringToHash("Speed");
        private static readonly int GroundedParameter = Animator.StringToHash("Grounded");

        [SerializeField] private Animator animator;
        [SerializeField] private CharacterController controller;
        [SerializeField, Min(0f)] private float walkThreshold = 0.15f;
        [SerializeField, Min(0f)] private float runThreshold = 3.5f;

        private void Awake()
        {
            if (controller == null) controller = GetComponent<CharacterController>();
            if (animator == null) animator = GetComponentInChildren<Animator>();
        }

        private void LateUpdate()
        {
            if (animator == null || controller == null) return;
            var velocity = controller.velocity;
            var planarSpeed = new Vector2(velocity.x, velocity.z).magnitude;
            float stateSpeed = planarSpeed < walkThreshold ? 0f : planarSpeed < runThreshold ? 1f : 2f;
            animator.SetFloat(SpeedParameter, stateSpeed);
            animator.SetBool(GroundedParameter, controller.isGrounded);
        }
    }
}

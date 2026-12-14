using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character3D
{
    [RequireComponent(typeof(CharacterController))]
    public sealed class ThirdPersonActor : PrototypeActor
    {
        [SerializeField] private Transform cameraHeading;
        [SerializeField, Min(0f)] private float speed = 5f;
        [SerializeField, Min(0f)] private float turnRate = 720f;
        [SerializeField, Min(0f)] private float jumpHeight = 1.4f;
        [SerializeField, Min(0.01f)] private float gravity = 20f;

        private CharacterController controller;
        private Vector2 movement;
        private float verticalSpeed;
        private bool jumpRequested;

        protected override void Awake()
        {
            base.Awake();
            controller = GetComponent<CharacterController>();
        }

        public override void SubmitMovement(Vector2 input) => movement = Vector2.ClampMagnitude(input, 1f);

        public override void RequestJump()
        {
            if (CanMove) jumpRequested = true;
        }

        private void Update()
        {
            if (!CanMove)
            {
                jumpRequested = false;
                return;
            }
            var heading = cameraHeading == null
                ? Quaternion.identity : Quaternion.Euler(0f, cameraHeading.eulerAngles.y, 0f);
            Vector3 planar = heading * new Vector3(movement.x, 0f, movement.y);
            if (planar.sqrMagnitude > 0.001f)
                transform.rotation = Quaternion.RotateTowards(transform.rotation,
                    Quaternion.LookRotation(planar), turnRate * Time.deltaTime);

            if (controller.isGrounded)
            {
                verticalSpeed = jumpRequested ? Mathf.Sqrt(2f * gravity * jumpHeight) : -2f;
            }
            else verticalSpeed -= gravity * Time.deltaTime;

            controller.Move((planar * speed + Vector3.up * verticalSpeed) * Time.deltaTime);
            jumpRequested = false;
        }

        protected override void ResetBody(Vector3 position, Quaternion rotation)
        {
            bool wasEnabled = controller.enabled;
            controller.enabled = false;
            transform.SetPositionAndRotation(position, rotation);
            controller.enabled = wasEnabled;
            verticalSpeed = 0f;
            jumpRequested = false;
        }
    }
}

using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(Rigidbody2D), typeof(HorizontalMotor2D), typeof(CapsuleCollider2D))]
    public sealed class SideViewActor : PrototypeActor
    {
        [SerializeField] private Transform groundProbe;
        [SerializeField] private LayerMask groundLayers;
        [SerializeField, Min(0.01f)] private float groundRadius = 0.10f;
        [SerializeField, Min(0f)] private float jumpSpeed = 7f;

        private Rigidbody2D body;
        private HorizontalMotor2D motor;
        private bool jumpRequested;

        protected override void Awake()
        {
            base.Awake();
            body = GetComponent<Rigidbody2D>();
            motor = GetComponent<HorizontalMotor2D>();
        }

        public override void SubmitMovement(Vector2 input)
        {
            if (motor != null) motor.SetHorizontalIntent(CanMove ? input.x : 0f);
        }

        public override void RequestJump()
        {
            if (CanMove) jumpRequested = true;
        }

        private void FixedUpdate()
        {
            if (!CanMove)
                motor.SetHorizontalIntent(0f);
            else if (jumpRequested && groundProbe != null && body.linearVelocityY <= 0.01f &&
                Physics2D.OverlapCircle(groundProbe.position, groundRadius, groundLayers) != null)
                body.linearVelocityY = jumpSpeed;

            jumpRequested = false;
        }

        protected override void ResetBody(Vector3 position, Quaternion rotation)
        {
            body.position = position;
            body.rotation = rotation.eulerAngles.z;
            body.linearVelocity = Vector2.zero;
            body.angularVelocity = 0f;
            jumpRequested = false;
        }
    }
}

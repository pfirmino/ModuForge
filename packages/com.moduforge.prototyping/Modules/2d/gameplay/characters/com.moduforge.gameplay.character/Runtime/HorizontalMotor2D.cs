using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody2D))]
    public sealed class HorizontalMotor2D : MonoBehaviour
    {
        [SerializeField, Min(0f), Tooltip("Maximum horizontal speed in world units per second.")]
        private float maximumSpeed = 5f;

        [SerializeField, Min(0f), Tooltip("Horizontal velocity change in world units per second squared.")]
        private float acceleration = 25f;

        private Rigidbody2D body;
        private float intent;
        public float SpeedMultiplier { get; private set; } = 1f;
        public float MaximumSpeed => maximumSpeed;

        public void SetSpeedMultiplier(float multiplier) =>
            SpeedMultiplier = float.IsFinite(multiplier) ? Mathf.Max(0f, multiplier) : 1f;

        private void Awake()
        {
            body = GetComponent<Rigidbody2D>();
        }

        /// <summary>Sets the horizontal intent from -1 (left) to 1 (right).</summary>
        public void SetHorizontalIntent(float value)
        {
            intent = float.IsFinite(value) ? Mathf.Clamp(value, -1f, 1f) : 0f;
        }

        private void FixedUpdate()
        {
            float target = intent * Mathf.Max(0f, maximumSpeed) * SpeedMultiplier;
            body.linearVelocityX = Mathf.MoveTowards(body.linearVelocityX, target,
                Mathf.Max(0f, acceleration) * Time.fixedDeltaTime);
        }

        private void OnDisable()
        {
            intent = 0f;
        }
    }
}

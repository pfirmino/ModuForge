using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Vehicles2D
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody2D), typeof(BoxCollider2D))]
    public sealed class PrototypeCar2D : MonoBehaviour, IPrototypeVehicle
    {
        [SerializeField, Min(0f), Tooltip("Maximum horizontal speed in world units per second.")]
        private float maximumSpeed = 7f;
        [SerializeField, Min(0f), Tooltip("Acceleration and braking in world units per second squared.")]
        private float acceleration = 18f;

        private Rigidbody2D body;
        private float throttle;

        private void Awake() => body = GetComponent<Rigidbody2D>();

        public void SetDriveInput(Vector2 input) =>
            throttle = float.IsFinite(input.x) ? Mathf.Clamp(input.x, -1f, 1f) : 0f;

        private void FixedUpdate()
        {
            body.linearVelocityX = Mathf.MoveTowards(body.linearVelocityX,
                maximumSpeed * throttle, acceleration * Time.fixedDeltaTime);
        }

        private void OnDisable() => throttle = 0f;
    }
}

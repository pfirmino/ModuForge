using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Vehicles3D
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody), typeof(BoxCollider))]
    public sealed class PrototypeCar3D : MonoBehaviour, IPrototypeVehicle
    {
        [SerializeField, Min(0f), Tooltip("Maximum forward or reverse speed in world units per second.")]
        private float maximumSpeed = 10f;
        [SerializeField, Min(0f), Tooltip("Acceleration and braking in world units per second squared.")]
        private float acceleration = 15f;
        [SerializeField, Min(0f), Tooltip("Maximum steering rate in degrees per second.")]
        private float steeringRate = 95f;

        private Rigidbody body;
        private Vector2 driveInput;

        private void Awake() => body = GetComponent<Rigidbody>();

        public void SetDriveInput(Vector2 input) => driveInput = new Vector2(
            float.IsFinite(input.x) ? Mathf.Clamp(input.x, -1f, 1f) : 0f,
            float.IsFinite(input.y) ? Mathf.Clamp(input.y, -1f, 1f) : 0f);

        private void FixedUpdate()
        {
            var velocity = body.linearVelocity;
            var forward = body.rotation * Vector3.forward;
            float speed = Vector3.Dot(velocity, forward);
            speed = Mathf.MoveTowards(speed, maximumSpeed * driveInput.y, acceleration * Time.fixedDeltaTime);
            if (Mathf.Abs(speed) > 0.01f)
            {
                float yaw = driveInput.x * Mathf.Sign(speed) * steeringRate * Time.fixedDeltaTime;
                var rotation = Quaternion.AngleAxis(yaw, Vector3.up) * body.rotation;
                body.MoveRotation(rotation);
                forward = rotation * Vector3.forward;
            }
            var planar = Vector3.ProjectOnPlane(forward, Vector3.up).normalized * speed;
            body.linearVelocity = planar + Vector3.up * velocity.y;
        }

        private void OnDisable() => driveInput = Vector2.zero;
    }
}

using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character3D
{
    [RequireComponent(typeof(Camera))]
    public sealed class ThirdPersonCamera : MonoBehaviour, IPrototypeLook
    {
        [SerializeField] private Transform target;
        [SerializeField] private Vector3 pivotOffset = new Vector3(0f, 1.5f, 0f);
        [SerializeField, Min(0.2f)] private float distance = 4f;
        [SerializeField, Min(0f)] private float lookSensitivity = 0.15f;
        [SerializeField, Min(0.01f)] private float obstructionRadius = 0.2f;
        [SerializeField] private LayerMask obstructionLayers;

        private float yaw;
        private float pitch = 15f;

        private void OnEnable()
        {
            yaw = transform.eulerAngles.y;
            GetComponent<Camera>().orthographic = false;
        }

        public void AddLook(Vector2 delta)
        {
            yaw = Mathf.Repeat(yaw + delta.x * lookSensitivity, 360f);
            pitch = Mathf.Clamp(pitch - delta.y * lookSensitivity, -65f, 75f);
        }

        private void LateUpdate()
        {
            if (target == null) return;
            var rotation = Quaternion.Euler(pitch, yaw, 0f);
            var pivot = target.position + pivotOffset;
            var direction = rotation * Vector3.back;
            var offset = distance;
            if (Physics.SphereCast(pivot, obstructionRadius, direction, out var hit,
                distance, obstructionLayers, QueryTriggerInteraction.Ignore))
                offset = Mathf.Max(0.01f, hit.distance - obstructionRadius);
            transform.SetPositionAndRotation(pivot + direction * offset, rotation);
        }
    }
}

using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(Camera))]
    public sealed class SideViewCamera : MonoBehaviour
    {
        [SerializeField] private Transform target;
        [SerializeField] private Vector3 offset = new Vector3(0f, 1f, -10f);
        [SerializeField, Min(0.1f)] private float orthographicSize = 5f;
        [SerializeField, Min(0f)] private float followRate = 8f;

        private void OnEnable()
        {
            var camera = GetComponent<Camera>();
            camera.orthographic = true;
            camera.orthographicSize = orthographicSize;
            if (target != null) transform.position = target.position + offset;
        }

        private void LateUpdate()
        {
            if (target == null) return;
            float weight = followRate <= 0f ? 1f : 1f - Mathf.Exp(-followRate * Time.deltaTime);
            transform.position = Vector3.Lerp(transform.position, target.position + offset, weight);
        }
    }
}

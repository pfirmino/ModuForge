using UnityEngine;

namespace ModuForge.Gameplay.Platforms3D
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody))]
    public sealed class ShuttlePlatform3D : MonoBehaviour
    {
        [SerializeField, Tooltip("World-space offset from the start position to the far end.")]
        private Vector3 travel = new Vector3(3f, 0f, 0f);

        [SerializeField, Min(0f), Tooltip("Seconds to travel one way. Zero keeps the platform still.")]
        private float tripDuration = 2f;

        private Rigidbody body;
        private Vector3 origin;
        private float elapsed;

        private void OnEnable()
        {
            body = GetComponent<Rigidbody>();
            origin = body.position;
            elapsed = 0f;
        }

        private void FixedUpdate()
        {
            if (!body.isKinematic || tripDuration <= 0f)
                return;

            elapsed += Time.fixedDeltaTime;
            float phase = Mathf.PingPong(elapsed / tripDuration, 1f);
            body.MovePosition(origin + travel * phase);
        }
    }
}

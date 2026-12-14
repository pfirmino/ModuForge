using UnityEngine;

namespace ModuForge.Gameplay.Platforms2D
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(Rigidbody2D))]
    public sealed class ShuttlePlatform2D : MonoBehaviour
    {
        [SerializeField, Tooltip("World-space offset from the start position to the far end.")]
        private Vector2 travel = new Vector2(3f, 0f);

        [SerializeField, Min(0f), Tooltip("Seconds to travel one way. Zero keeps the platform still.")]
        private float tripDuration = 2f;

        private Rigidbody2D body;
        private Vector2 origin;
        private float elapsed;

        private void OnEnable()
        {
            body = GetComponent<Rigidbody2D>();
            origin = body.position;
            elapsed = 0f;
        }

        private void FixedUpdate()
        {
            if (body.bodyType != RigidbodyType2D.Kinematic || tripDuration <= 0f)
                return;

            elapsed += Time.fixedDeltaTime;
            float phase = Mathf.PingPong(elapsed / tripDuration, 1f);
            body.MovePosition(origin + travel * phase);
        }
    }
}

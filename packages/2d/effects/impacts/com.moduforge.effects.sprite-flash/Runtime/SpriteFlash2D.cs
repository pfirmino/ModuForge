using UnityEngine;

namespace ModuForge.Effects.SpriteFlash
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(SpriteRenderer))]
    public sealed class SpriteFlash2D : MonoBehaviour
    {
        [SerializeField] private Color flashColor = Color.white;
        [SerializeField, Min(0f), Tooltip("Flash duration in seconds.")]
        private float duration = 0.12f;

        private SpriteRenderer target;
        private Color originalColor;
        private float remaining;

        private void Awake()
        {
            target = GetComponent<SpriteRenderer>();
        }

        public void Flash()
        {
            if (!isActiveAndEnabled || duration <= 0f)
                return;
            if (remaining <= 0f)
                originalColor = target.color;
            target.color = flashColor;
            remaining = duration;
        }

        private void Update()
        {
            if (remaining <= 0f)
                return;
            remaining -= Time.deltaTime;
            if (remaining <= 0f)
                Restore();
        }

        private void OnDisable()
        {
            if (remaining > 0f)
                Restore();
        }

        private void Restore()
        {
            target.color = originalColor;
            remaining = 0f;
        }
    }
}

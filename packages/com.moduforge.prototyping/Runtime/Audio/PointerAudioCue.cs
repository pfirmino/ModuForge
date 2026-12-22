using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

namespace ModuForge.Prototyping
{
    [RequireComponent(typeof(AudioSource), typeof(Collider))]
    public sealed class PointerAudioCue : MonoBehaviour
    {
        [SerializeField] private Camera inputCamera;
        [SerializeField] private AudioSource source;
        [SerializeField, Min(0.1f)] private float rayDistance = 100f;

        public int TriggerCount { get; private set; }

        private void Update()
        {
#if ENABLE_INPUT_SYSTEM
            if (Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame)
                TryPlayAtScreenPoint(Mouse.current.position.ReadValue());
#elif ENABLE_LEGACY_INPUT_MANAGER
            if (Input.GetMouseButtonDown(0))
                TryPlayAtScreenPoint(Input.mousePosition);
#endif
        }

        public bool TryPlayAtScreenPoint(Vector2 point)
        {
            if (inputCamera == null || source == null || source.clip == null)
                return false;

            if (!Physics.Raycast(inputCamera.ScreenPointToRay(point), out RaycastHit hit, rayDistance) ||
                hit.collider.gameObject != gameObject)
                return false;

            source.PlayOneShot(source.clip);
            TriggerCount++;
            return true;
        }
    }
}

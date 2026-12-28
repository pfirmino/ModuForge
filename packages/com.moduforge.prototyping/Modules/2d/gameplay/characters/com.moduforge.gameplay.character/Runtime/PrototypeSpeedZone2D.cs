using System.Collections.Generic;
using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(Collider2D))]
    public sealed class PrototypeSpeedZone2D : MonoBehaviour
    {
        [SerializeField, Min(0f)] private float multiplier = 1.5f;
        [SerializeField, Min(0f)] private float duration = 3f;
        [SerializeField] private string statusLabel = "Speed boost";
        [SerializeField] private PrototypeRun run;
        [SerializeField] private GameObject visible;
        private readonly Dictionary<PrototypeSpeedStatus2D, int> occupants = new();
        private bool consumed;

        public float Multiplier => multiplier;
        public float Duration => duration;
        public string StatusLabel => statusLabel;

        private void OnEnable()
        {
            if (run != null) run.ResetRequested += ResetZone;
        }

        private void OnDisable()
        {
            if (run != null) run.ResetRequested -= ResetZone;
            foreach (var status in occupants.Keys)
                if (status != null) status.Remove(this);
            occupants.Clear();
        }

        private void OnTriggerEnter2D(Collider2D other)
        {
            var status = other.GetComponentInParent<PrototypeSpeedStatus2D>();
            if (status == null) return;
            if (occupants.TryGetValue(status, out int count)) { occupants[status] = count + 1; return; }
            occupants[status] = 1;
            if (consumed || !status.Apply(this, multiplier, duration, statusLabel)) return;
            if (duration > 0)
            {
                consumed = true;
                if (visible != null) visible.SetActive(false);
            }
        }

        private void OnTriggerExit2D(Collider2D other)
        {
            var status = other.GetComponentInParent<PrototypeSpeedStatus2D>();
            if (status == null || !occupants.TryGetValue(status, out int count)) return;
            if (count > 1) occupants[status] = count - 1;
            else
            {
                occupants.Remove(status);
                if (duration <= 0) status.Remove(this);
            }
        }

        private void ResetZone()
        {
            consumed = false;
            occupants.Clear();
            if (visible != null) visible.SetActive(true);
        }
    }
}

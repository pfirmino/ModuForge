using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Events;

namespace ModuForge.Gameplay.Interactables3D
{
    [DisallowMultipleComponent]
    public sealed class TriggerOccupancy3D : MonoBehaviour
    {
        [SerializeField] private LayerMask acceptedLayers = ~0;
        [SerializeField] private UnityEvent firstEntered = new UnityEvent();
        [SerializeField] private UnityEvent lastExited = new UnityEvent();

        private readonly HashSet<Collider> occupants = new HashSet<Collider>();

        public bool IsOccupied => occupants.Count > 0;

        private void OnTriggerEnter(Collider other)
        {
            if (isActiveAndEnabled && (acceptedLayers.value & (1 << other.gameObject.layer)) != 0
                && occupants.Add(other) && occupants.Count == 1)
                firstEntered.Invoke();
        }

        private void OnTriggerExit(Collider other)
        {
            if (isActiveAndEnabled && occupants.Remove(other) && occupants.Count == 0)
                lastExited.Invoke();
        }

        private void FixedUpdate()
        {
            if (occupants.RemoveWhere(collider => !collider || !collider.enabled
                || !collider.gameObject.activeInHierarchy) > 0 && occupants.Count == 0)
                lastExited.Invoke();
        }

        private void OnDisable()
        {
            occupants.Clear();
        }
    }
}

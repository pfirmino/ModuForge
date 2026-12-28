using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(PrototypeObjective))]
    public sealed class PrototypeActivationVisual2D : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer visual;
        [SerializeField] private Color inactiveColor = new(0.5f, 0.4f, 0.2f);
        [SerializeField] private Color activeColor = Color.green;
        private PrototypeObjective objective;

        private void Awake() => objective = GetComponent<PrototypeObjective>();
        private void LateUpdate()
        {
            if (visual != null) visual.color = objective.Completed ? activeColor : inactiveColor;
        }
    }
}

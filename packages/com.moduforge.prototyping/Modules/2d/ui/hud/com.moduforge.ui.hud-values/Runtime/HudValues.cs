using UnityEngine;
using UnityEngine.UIElements;

namespace ModuForge.UI.HudValues
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(UIDocument))]
    public sealed class HudValues : MonoBehaviour
    {
        [SerializeField] private string progressElement = "progress";
        [SerializeField] private string counterElement = "counter";

        private UIDocument document;
        private VisualElement root;
        private float progress;
        private string counter = "";

        private void OnEnable()
        {
            document = GetComponent<UIDocument>();
            Refresh();
        }

        private void LateUpdate()
        {
            if (document.rootVisualElement != root)
                Refresh();
        }

        /// <summary>Sets a normalized value from 0 to 1 for health, loading or progress.</summary>
        public void SetProgress(float value)
        {
            progress = float.IsFinite(value) ? Mathf.Clamp01(value) : 0f;
            Refresh();
        }

        public void SetCount(int value) => SetCounterText(value.ToString());

        public void SetCounterText(string value)
        {
            counter = value ?? "";
            Refresh();
        }

        private void Refresh()
        {
            if (!document)
                return;
            root = document.rootVisualElement;
            var bar = root?.Q<ProgressBar>(progressElement);
            if (bar != null)
                bar.value = Mathf.Lerp(bar.lowValue, bar.highValue, progress);
            var label = root?.Q<Label>(counterElement);
            if (label != null)
                label.text = counter;
        }
    }
}

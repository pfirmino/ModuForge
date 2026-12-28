using ModuForge.Gameplay.Prototype;
using UnityEngine;
using UnityEngine.UIElements;

namespace ModuForge.UI.HudValues
{
    [RequireComponent(typeof(UIDocument))]
    public sealed class PrototypeRunScreen : MonoBehaviour
    {
        [SerializeField] private PrototypeRun run;

        private UIDocument document;
        private VisualElement screen;
        private VisualElement overlay;
        private Label title;
        private Label counter;
        private Label objective;
        private Label feedback;
        private Label status;
        private ProgressBar progress;
        private Button play;
        private Button resume;
        private Button restart;

        private void OnEnable()
        {
            document = GetComponent<UIDocument>();
            if (run != null) run.Changed += Refresh;
            Build();
        }

        private void LateUpdate()
        {
            if (screen == null || screen.parent != document.rootVisualElement) Build();
        }

        private void OnDisable()
        {
            if (run != null) run.Changed -= Refresh;
            screen?.RemoveFromHierarchy();
            screen = null;
        }

        private void Build()
        {
            var root = document.rootVisualElement;
            if (root == null || run == null) return;
            screen?.RemoveFromHierarchy();

            screen = new VisualElement { name = "moduforge-run-screen", pickingMode = PickingMode.Ignore };
            screen.style.position = Position.Absolute;
            screen.style.top = 0f;
            screen.style.left = 0f;
            screen.style.right = 0f;
            screen.style.bottom = 0f;
            var hud = new VisualElement { pickingMode = PickingMode.Ignore };
            hud.style.width = 220f;
            hud.style.marginLeft = 12f;
            hud.style.marginTop = 12f;
            counter = new Label { pickingMode = PickingMode.Ignore };
            progress = new ProgressBar { lowValue = 0f, highValue = 1f, pickingMode = PickingMode.Ignore };
            hud.Add(counter);
            hud.Add(progress);
            objective = new Label { name = "objective-status", pickingMode = PickingMode.Ignore };
            feedback = new Label { name = "action-feedback", pickingMode = PickingMode.Ignore };
            status = new Label { name = "modifier-status", pickingMode = PickingMode.Ignore };
            hud.style.width = 360f;
            foreach (var label in new[] { objective, feedback, status })
            {
                label.style.color = Color.white;
                label.style.whiteSpace = WhiteSpace.Normal;
                hud.Add(label);
            }
            screen.Add(hud);

            overlay = new VisualElement();
            overlay.style.position = Position.Absolute;
            overlay.style.top = 0f;
            overlay.style.left = 0f;
            overlay.style.right = 0f;
            overlay.style.bottom = 0f;
            overlay.style.alignItems = Align.Center;
            overlay.style.justifyContent = Justify.Center;
            overlay.style.backgroundColor = new Color(0.06f, 0.09f, 0.13f, 0.9f);
            overlay.style.color = Color.white;
            title = new Label();
            title.style.fontSize = 24f;
            play = new Button(run.Begin) { text = "Play" };
            resume = new Button(run.Resume) { text = "Resume" };
            restart = new Button(run.Restart) { text = "Restart" };
            overlay.Add(title);
            overlay.Add(play);
            overlay.Add(resume);
            overlay.Add(restart);
            screen.Add(overlay);
            root.Add(screen);
            Refresh();
        }

        private void Refresh()
        {
            if (screen == null) return;
            counter.text = $"Collectibles  {run.Pickups} / {run.RequiredPickups}";
            objective.text = run.RequiredActivations > 0 ? $"Objectives  {run.Activations} / {run.RequiredActivations}" : "";
            feedback.text = run.Feedback;
            status.text = run.Status;
            progress.value = run.RequiredPickups == 0 ? 1f : Mathf.Clamp01((float)run.Pickups / run.RequiredPickups);
            overlay.style.display = run.Phase == RunPhase.Playing ? DisplayStyle.None : DisplayStyle.Flex;
            title.text = run.Phase switch
            {
                RunPhase.Ready => "Ready",
                RunPhase.Paused => "Paused",
                RunPhase.Victory => "Victory",
                RunPhase.Failure => "Try again",
                _ => ""
            };
            play.style.display = run.Phase == RunPhase.Ready ? DisplayStyle.Flex : DisplayStyle.None;
            resume.style.display = run.Phase == RunPhase.Paused ? DisplayStyle.Flex : DisplayStyle.None;
            restart.style.display = run.Phase is RunPhase.Paused or RunPhase.Victory or RunPhase.Failure
                ? DisplayStyle.Flex : DisplayStyle.None;
        }
    }
}

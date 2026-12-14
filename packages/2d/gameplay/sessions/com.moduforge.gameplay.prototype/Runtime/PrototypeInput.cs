using UnityEngine;
using UnityEngine.InputSystem;

namespace ModuForge.Gameplay.Prototype
{
    [DisallowMultipleComponent]
    public sealed class PrototypeInput : MonoBehaviour
    {
        [SerializeField] private PrototypeActor actor;
        [SerializeField] private MonoBehaviour lookReceiver;
        [SerializeField] private InputActionReference move;
        [SerializeField] private InputActionReference jump;
        [SerializeField] private InputActionReference look;
        [SerializeField] private InputActionReference pause;

        private InputActionMap defaults;

        private void Awake()
        {
            defaults = new InputActionMap("ModuForge Prototype");
            var defaultMove = defaults.AddAction("Move", InputActionType.Value);
            defaultMove.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/w").With("Down", "<Keyboard>/s")
                .With("Left", "<Keyboard>/a").With("Right", "<Keyboard>/d");
            defaultMove.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/upArrow").With("Down", "<Keyboard>/downArrow")
                .With("Left", "<Keyboard>/leftArrow").With("Right", "<Keyboard>/rightArrow");
            defaultMove.AddBinding("<Gamepad>/leftStick");
            defaults.AddAction("Jump", InputActionType.Button, "<Keyboard>/space").AddBinding("<Gamepad>/buttonSouth");
            defaults.AddAction("Look", InputActionType.PassThrough, "<Mouse>/delta");
            defaults.AddAction("Pause", InputActionType.Button, "<Keyboard>/escape").AddBinding("<Gamepad>/start");
        }

        private void OnEnable() => defaults.Enable();

        private void OnDisable()
        {
            defaults.Disable();
            if (actor != null) actor.SubmitMovement(Vector2.zero);
        }

        private void OnDestroy() => defaults.Dispose();

        private InputAction Action(InputActionReference reference, string name) =>
            reference != null && reference.action != null ? reference.action : defaults[name];

        private void Update()
        {
            if (actor == null || actor.Run == null) return;
            var run = actor.Run;
            if (Action(pause, "Pause").WasPressedThisFrame())
            {
                if (run.Phase == RunPhase.Paused) run.Resume();
                else run.Pause();
            }
            if (run.Phase != RunPhase.Playing) return;
            actor.SubmitMovement(Action(move, "Move").ReadValue<Vector2>());
            if (Action(jump, "Jump").WasPressedThisFrame()) actor.RequestJump();
            if (lookReceiver is IPrototypeLook receiver)
                receiver.AddLook(Action(look, "Look").ReadValue<Vector2>());
        }
    }

    public interface IPrototypeLook
    {
        void AddLook(Vector2 delta);
    }
}

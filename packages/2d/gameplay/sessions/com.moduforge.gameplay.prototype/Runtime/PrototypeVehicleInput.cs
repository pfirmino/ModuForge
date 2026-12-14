using UnityEngine;
using UnityEngine.InputSystem;

namespace ModuForge.Gameplay.Prototype
{
    public interface IPrototypeVehicle
    {
        void SetDriveInput(Vector2 input);
    }

    [DisallowMultipleComponent]
    public sealed class PrototypeVehicleInput : MonoBehaviour
    {
        [SerializeField] private MonoBehaviour vehicle;
        private IPrototypeVehicle receiver;

        private void Awake() => receiver = vehicle as IPrototypeVehicle;

        private void Update()
        {
            if (receiver == null) return;
            Vector2 input = Vector2.zero;
            var keyboard = Keyboard.current;
            if (keyboard != null)
            {
                input.x = Axis(keyboard.dKey.isPressed || keyboard.rightArrowKey.isPressed,
                    keyboard.aKey.isPressed || keyboard.leftArrowKey.isPressed);
                input.y = Axis(keyboard.wKey.isPressed || keyboard.upArrowKey.isPressed,
                    keyboard.sKey.isPressed || keyboard.downArrowKey.isPressed);
            }
            if (input == Vector2.zero && Gamepad.current != null)
                input = Gamepad.current.leftStick.ReadValue();
            receiver.SetDriveInput(input);
        }

        private void OnDisable() => receiver?.SetDriveInput(Vector2.zero);
        private static float Axis(bool positive, bool negative) =>
            (positive ? 1f : 0f) - (negative ? 1f : 0f);
    }
}

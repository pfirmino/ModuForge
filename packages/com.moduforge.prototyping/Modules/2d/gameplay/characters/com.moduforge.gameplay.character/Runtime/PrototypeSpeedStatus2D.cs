using System.Collections.Generic;
using ModuForge.Gameplay.Prototype;
using UnityEngine;

namespace ModuForge.Gameplay.Character
{
    [RequireComponent(typeof(HorizontalMotor2D), typeof(SideViewActor))]
    public sealed class PrototypeSpeedStatus2D : MonoBehaviour
    {
        private struct Modifier { public float Multiplier; public float Expiry; public string Label; }
        private readonly Dictionary<PrototypeSpeedZone2D, Modifier> modifiers = new();
        private readonly List<PrototypeSpeedZone2D> expired = new();
        private HorizontalMotor2D motor;
        private SideViewActor actor;

        private void Awake()
        {
            actor = GetComponent<SideViewActor>();
            motor = GetComponent<HorizontalMotor2D>();
        }

        private void OnEnable()
        {
            if (actor.Run != null) actor.Run.ResetRequested += Clear;
        }

        private void OnDisable()
        {
            if (actor.Run != null) actor.Run.ResetRequested -= Clear;
            Clear();
        }

        public bool Apply(PrototypeSpeedZone2D source, float multiplier, float duration, string label)
        {
            if (actor.Run == null || actor.Run.Phase != RunPhase.Playing || modifiers.ContainsKey(source)) return false;
            modifiers[source] = new Modifier { Multiplier = Mathf.Max(0f, multiplier),
                Expiry = duration > 0 ? Time.time + duration : float.PositiveInfinity, Label = label };
            Refresh();
            return true;
        }

        public void Remove(PrototypeSpeedZone2D source)
        {
            if (modifiers.Remove(source)) Refresh();
        }

        private void Update()
        {
            expired.Clear();
            foreach (var pair in modifiers)
                if (pair.Key == null || Time.time >= pair.Value.Expiry) expired.Add(pair.Key);
            foreach (var source in expired) modifiers.Remove(source);
            if (expired.Count > 0) Refresh();
        }

        private void Clear()
        {
            modifiers.Clear();
            Refresh();
        }

        private void Refresh()
        {
            float multiplier = 1f;
            var labels = new List<string>();
            foreach (var value in modifiers.Values)
            {
                multiplier *= value.Multiplier;
                labels.Add(value.Label);
            }
            motor.SetSpeedMultiplier(multiplier);
            if (actor.Run != null) actor.Run.ReportStatus(string.Join(" + ", labels));
        }
    }
}

using System;
using UnityEngine;

namespace ModuForge.Gameplay.Prototype
{
    public enum RunPhase { Ready, Playing, Paused, Victory, Failure }

    [DisallowMultipleComponent]
    public sealed class PrototypeRun : MonoBehaviour
    {
        [SerializeField, Min(0)] private int requiredPickups = 1;
        [SerializeField, Min(0)] private int requiredActivations;

        public RunPhase Phase { get; private set; }
        public int Pickups { get; private set; }
        public int RequiredPickups => Mathf.Max(0, requiredPickups);
        public int Activations { get; private set; }
        public int RequiredActivations => Mathf.Max(0, requiredActivations);
        public string Feedback { get; private set; } = "";
        public string Status { get; private set; } = "";
        public event Action Changed;
        public event Action ResetRequested;

        private float previousTimeScale;
        private bool ownsPause;

        public void Begin()
        {
            if (Phase == RunPhase.Ready)
                Restart();
        }

        public void Restart()
        {
            ReleasePause();
            Pickups = 0;
            Activations = 0;
            Feedback = "Restarted";
            Status = "";
            Phase = RunPhase.Playing;
            ResetRequested?.Invoke();
            Changed?.Invoke();
        }

        public void Pause()
        {
            if (Phase != RunPhase.Playing) return;
            previousTimeScale = Time.timeScale;
            ownsPause = true;
            Time.timeScale = 0f;
            Change(RunPhase.Paused);
        }

        public void Resume()
        {
            if (Phase != RunPhase.Paused) return;
            ReleasePause();
            Change(RunPhase.Playing);
        }

        public bool Collect()
        {
            if (Phase != RunPhase.Playing) return false;
            if (Pickups < int.MaxValue) Pickups++;
            Feedback = "Collected";
            Changed?.Invoke();
            return true;
        }

        public bool TryExit()
        {
            if (Phase != RunPhase.Playing) return false;
            if (Pickups < RequiredPickups || Activations < RequiredActivations)
            {
                ReportFeedback("Exit locked: complete objectives");
                return false;
            }
            Feedback = "Victory";
            Change(RunPhase.Victory);
            return true;
        }

        public bool TryActivate()
        {
            if (Phase != RunPhase.Playing || Activations >= RequiredActivations) return false;
            if (Pickups < RequiredPickups)
            {
                ReportFeedback("Activation locked: collect objectives");
                return false;
            }
            Activations++;
            Feedback = "Activated";
            Changed?.Invoke();
            return true;
        }

        public void ReportFeedback(string message)
        {
            if (Feedback == message) return;
            Feedback = message ?? "";
            Changed?.Invoke();
        }

        public void ReportStatus(string message)
        {
            if (Status == message) return;
            Status = message ?? "";
            Changed?.Invoke();
        }

        public bool Fail()
        {
            if (Phase != RunPhase.Playing) return false;
            Feedback = "Failed: restart";
            Change(RunPhase.Failure);
            return true;
        }

        private void Change(RunPhase phase)
        {
            Phase = phase;
            Changed?.Invoke();
        }

        private void ReleasePause()
        {
            if (!ownsPause) return;
            Time.timeScale = previousTimeScale;
            ownsPause = false;
        }

        private void OnDisable()
        {
            ReleasePause();
            if (Phase == RunPhase.Paused) Change(RunPhase.Playing);
        }
    }
}

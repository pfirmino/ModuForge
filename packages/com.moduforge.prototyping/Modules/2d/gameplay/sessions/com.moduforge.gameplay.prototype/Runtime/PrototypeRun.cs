using System;
using UnityEngine;

namespace ModuForge.Gameplay.Prototype
{
    public enum RunPhase { Ready, Playing, Paused, Victory, Failure }

    [DisallowMultipleComponent]
    public sealed class PrototypeRun : MonoBehaviour
    {
        [SerializeField, Min(0)] private int requiredPickups = 1;

        public RunPhase Phase { get; private set; }
        public int Pickups { get; private set; }
        public int RequiredPickups => Mathf.Max(0, requiredPickups);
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
            Changed?.Invoke();
            return true;
        }

        public bool TryExit()
        {
            if (Phase != RunPhase.Playing || Pickups < RequiredPickups) return false;
            Change(RunPhase.Victory);
            return true;
        }

        public bool Fail()
        {
            if (Phase != RunPhase.Playing) return false;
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

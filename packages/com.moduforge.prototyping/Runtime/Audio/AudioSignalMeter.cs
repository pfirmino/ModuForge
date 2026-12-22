using UnityEngine;

namespace ModuForge.Prototyping
{
    /// <summary>Captures transient signal peaks for runtime audio verification.</summary>
    public sealed class AudioSignalMeter : MonoBehaviour
    {
        private volatile float peak;
        public float Peak => peak;

        private void OnAudioFilterRead(float[] data, int channels)
        {
            float maximum = peak;
            foreach (float sample in data)
            {
                float magnitude = sample < 0 ? -sample : sample;
                if (magnitude > maximum)
                    maximum = magnitude;
            }
            peak = maximum;
        }
    }
}

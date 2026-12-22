using System.Threading;
using UnityEngine;

namespace ModuForge.Prototyping
{
    /// <summary>Captures transient signal peaks for runtime audio verification.</summary>
    public sealed class AudioSignalMeter : MonoBehaviour
    {
        private float peak;

        public float Peak => Volatile.Read(ref peak);

        public void ResetPeak()
        {
            Interlocked.Exchange(ref peak, 0f);
        }

        private void OnAudioFilterRead(float[] data, int channels)
        {
            float maximum = 0f;
            foreach (float sample in data)
            {
                float magnitude = sample < 0 ? -sample : sample;
                if (magnitude > maximum)
                    maximum = magnitude;
            }

            float previous = Volatile.Read(ref peak);
            while (maximum > previous)
            {
                float observed = Interlocked.CompareExchange(ref peak, maximum, previous);
                if (observed == previous)
                    break;

                previous = observed;
            }
        }
    }
}

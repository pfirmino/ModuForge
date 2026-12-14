using UnityEngine;

namespace ModuForge.Effects.ParticleBurst
{
    [DisallowMultipleComponent]
    [RequireComponent(typeof(ParticleSystem))]
    public sealed class ParticleBurst : MonoBehaviour
    {
        [SerializeField, Min(0), Tooltip("Particles emitted for each request.")]
        private int particleCount = 12;

        private ParticleSystem particles;

        private void Awake()
        {
            particles = GetComponent<ParticleSystem>();
        }

        public void EmitBurst()
        {
            if (isActiveAndEnabled && particleCount > 0)
                particles.Emit(particleCount);
        }
    }
}

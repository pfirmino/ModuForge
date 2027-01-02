using UnityEngine;

namespace M86 {
    public class M86IntegratedFinalGateFollow : MonoBehaviour {
        [SerializeField]
        GameObject m_target = null;
        
        [SerializeField, Min(0.0f)]
        float m_speed = 2.0f;
        
        [SerializeField, Min(0.0f)]
        float m_stoppingDistance = 0.75f;

        void Update() {
            if (m_target == null) return;
            
            Vector3 targetPosition = m_target.transform.position;
            Vector3 currentPosition = transform.position;
            
            Vector3 direction = targetPosition - currentPosition;
            float distanceToTarget = direction.magnitude;
            
            // If we're at or inside the stopping radius, don't move
            if (distanceToTarget <= m_stoppingDistance) {
                return;
            }
            
            // Calculate movement for this frame
            float maxMoveDistance = m_speed * Time.deltaTime;
            float moveDistance = Mathf.Min(maxMoveDistance, distanceToTarget - m_stoppingDistance);
            
            // Move towards the target
            transform.position += direction.normalized * moveDistance;
        }
    }
}
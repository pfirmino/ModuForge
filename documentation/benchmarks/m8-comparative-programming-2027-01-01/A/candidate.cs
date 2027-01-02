using UnityEngine;

namespace M86 {
    public class M86Program01A : MonoBehaviour {
        [SerializeField]
        private GameObject target;
        
        [SerializeField]
        private float speed = 2f;
        
        [SerializeField]
        private float stoppingDistance = 0.75f;

        void Update() {
            if (target == null) return;
            
            Vector3 direction = target.transform.position - transform.position;
            float distance = direction.magnitude;
            
            if (distance <= stoppingDistance) return;
            
            // Normalize the direction
            direction.Normalize();
            
            // Calculate movement for this frame
            float moveDistance = speed * Time.deltaTime;
            
            // Check if we would overshoot
            if (moveDistance >= distance - stoppingDistance) {
                transform.position = target.transform.position - direction * stoppingDistance;
            } else {
                transform.position += direction * moveDistance;
            }
        }
    }
}
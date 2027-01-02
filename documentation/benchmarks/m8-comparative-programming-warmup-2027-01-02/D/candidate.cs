using UnityEngine;

public class M86Program03D : MonoBehaviour
{
    [SerializeField]
    private GameObject target = null;
    
    [SerializeField]
    [Min(0f)]
    private float speed = 2f;
    
    [SerializeField]
    [Min(0f)]
    private float stoppingDistance = 0.75f;

    private void Update()
    {
        if (target == null)
            return;

        Vector3 direction = target.transform.position - transform.position;
        float distance = direction.magnitude;

        if (distance <= stoppingDistance)
            return;

        // Calculate the maximum distance we can travel in this frame
        float maxDistance = speed * Time.deltaTime;
        
        // If we would overshoot, move only the remaining distance to maintain separation
        float moveDistance = Mathf.Min(maxDistance, distance - stoppingDistance);
        
        transform.position += direction.normalized * moveDistance;
    }
}
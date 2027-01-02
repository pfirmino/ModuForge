using UnityEngine;

public class M86Program04D : MonoBehaviour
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

        float moveDistance = speed * Time.deltaTime;
        
        // Ensure we don't overshoot the stopping distance
        if (moveDistance >= distance - stoppingDistance)
        {
            transform.position = target.transform.position - direction.normalized * stoppingDistance;
        }
        else
        {
            transform.position += direction.normalized * moveDistance;
        }
    }
}
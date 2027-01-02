using UnityEngine;

public class M86Program05D : MonoBehaviour
{
    [SerializeField]
    private GameObject target;

    [SerializeField]
    [Min(0f)]
    private float speed = 2f;

    [SerializeField]
    [Min(0f)]
    private float stoppingDistance = 0.75f;

    private void Update()
    {
        if (target == null) return;

        Vector3 direction = target.transform.position - transform.position;
        float distance = direction.magnitude;

        if (distance <= stoppingDistance)
            return;

        float moveDistance = speed * Time.deltaTime;
        if (moveDistance >= distance)
        {
            // Prevent overshooting
            transform.position = target.transform.position;
        }
        else
        {
            direction.Normalize();
            transform.position += direction * moveDistance;
        }
    }
}
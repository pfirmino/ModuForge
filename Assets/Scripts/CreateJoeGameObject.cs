using UnityEngine;

public class CreateJoeGameObject : MonoBehaviour
{
    [ContextMenu("Create Joe")]
    public void CreateJoe()
    {
        // Check if a GameObject named "Joe" already exists
        GameObject existingJoe = GameObject.Find("Joe");
        
        if (existingJoe != null)
        {
            Debug.Log("A GameObject named 'Joe' already exists.");
            return;
        }
        
        // Create the new GameObject with name "Joe"
        GameObject joeObject = new GameObject("Joe");
        
        // Optional: Add a transform component to make it more meaningful
        Transform joeTransform = joeObject.AddComponent<Transform>();
        
        Debug.Log("Created GameObject named 'Joe'");
    }
}
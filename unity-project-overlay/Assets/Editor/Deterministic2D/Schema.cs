#if UNITY_EDITOR
using System;
namespace Deterministic2D {
 [Serializable] public class AssemblySpec { public string scene; public ObjectSpec[] objects; public ReferenceSpec[] references; }
 [Serializable] public class ObjectSpec { public string id; public string path; public string prefab; public string[] components; public float[] position; public bool required = true; }
 [Serializable] public class ReferenceSpec { public string objectPath; public string component; public string property; public string targetPath; public string targetComponent; }
 [Serializable] public class Issue { public string code; public string path; public string component; public string property; public string detail; }
 [Serializable] public class Report { public string status; public string scene; public string gameobjects; public string references; public string compilation; public Issue[] issues; }
}
#endif

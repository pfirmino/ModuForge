#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.SceneManagement;
namespace Deterministic2D {
 public static class References {
  public static void Assign(Scene scene, ReferenceSpec r) {
   var go=SceneAccess.Find(scene,r.objectPath); if(!go) throw new Exception("Object missing: "+r.objectPath);
   var component=Components.Find(go,r.component);if(!component)throw new Exception("Component missing: "+r.component);
   var target=SceneAccess.Find(scene,r.targetPath);if(!target)throw new Exception("Target missing: "+r.targetPath);
   UnityEngine.Object value=target;
   if(!string.IsNullOrEmpty(r.targetComponent)) {value=Components.Find(target,r.targetComponent);if(!value)throw new Exception("Target component missing: "+r.targetComponent);}
   var serialized=new SerializedObject(component);var property=serialized.FindProperty(r.property);
   if(property==null || property.propertyType!=SerializedPropertyType.ObjectReference)throw new Exception("Not an object-reference serialized property: "+r.property);
   Undo.RecordObject(component,"Assign scene reference");property.objectReferenceValue=value;serialized.ApplyModifiedProperties();
  }
  public static bool Valid(Scene scene,ReferenceSpec r,out string detail) {
   detail="";var go=SceneAccess.Find(scene,r.objectPath);if(!go){detail="Owner missing";return false;}
   var component=Components.Find(go,r.component);if(!component){detail="Component missing";return false;}
   var serialized=new SerializedObject(component);var property=serialized.FindProperty(r.property);
   if(property==null || property.propertyType!=SerializedPropertyType.ObjectReference){detail="Property missing or not object reference";return false;}
   if(property.objectReferenceValue==null){detail="Required reference null or missing";return false;}
   var target=SceneAccess.Find(scene,r.targetPath);if(!target){detail="Target missing";return false;}
   UnityEngine.Object expected=target;
   if(!string.IsNullOrEmpty(r.targetComponent))expected=Components.Find(target,r.targetComponent);
   if(!expected || property.objectReferenceValue!=expected){detail="Reference points to wrong target";return false;}
   return true;
  }
 }
}
#endif

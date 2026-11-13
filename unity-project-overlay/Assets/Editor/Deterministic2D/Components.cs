#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEngine;
namespace Deterministic2D {
 public static class Components {
  public static Type Resolve(string name) {
   if(string.IsNullOrWhiteSpace(name)) return null;
   var type=Type.GetType(name,false);
   if(type==null) foreach(var assembly in AppDomain.CurrentDomain.GetAssemblies()) {
    type=assembly.GetType(name,false); if(type!=null) break;
    Type[] candidates; try { candidates=assembly.GetTypes(); } catch(System.Reflection.ReflectionTypeLoadException ex) { candidates=ex.Types; }
    foreach(var candidate in candidates) if(candidate!=null && candidate.Name==name && typeof(Component).IsAssignableFrom(candidate)) {
     if(type!=null) throw new Exception("Ambiguous component name: "+name);
     type=candidate;
    }
    if(type!=null) break;
   }
   return type!=null && typeof(Component).IsAssignableFrom(type)?type:null;
  }
  public static Component Find(GameObject go,string typeName) { var type=Resolve(typeName); return type==null?null:go.GetComponent(type); }
  public static void Ensure(GameObject go,string[] names) {
   if(names==null)return;
   foreach(var name in names) {var type=Resolve(name);if(type==null)throw new Exception("Component type not found: "+name);
    if(!go.GetComponent(type)) Undo.AddComponent(go,type);
   }
  }
 }
}
#endif

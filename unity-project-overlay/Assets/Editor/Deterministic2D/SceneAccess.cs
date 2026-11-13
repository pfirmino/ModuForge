#if UNITY_EDITOR
using System;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
namespace Deterministic2D {
 public static class SceneAccess {
  public static Scene Open(string scenePath) {
   if (string.IsNullOrEmpty(scenePath) || !scenePath.StartsWith("Assets/", StringComparison.Ordinal) || !scenePath.EndsWith(".unity", StringComparison.Ordinal)) throw new ArgumentException("Invalid scene path");
   var scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
   if (!scene.IsValid() || !scene.isLoaded) throw new Exception("Scene failed to load");
   return scene;
  }
  public static GameObject Find(Scene scene, string path) {
   if (string.IsNullOrWhiteSpace(path)) return null;
   var parts = path.Split('/');
   foreach (var root in scene.GetRootGameObjects()) {
    if (root.name != parts[0]) continue;
    Transform current = root.transform;
    for (int i=1;i<parts.Length && current!=null;i++) current = current.Find(parts[i]);
    return current ? current.gameObject : null;
   }
   return null;
  }
  public static GameObject Ensure(Scene scene, ObjectSpec item) {
   if (string.IsNullOrWhiteSpace(item.path)) throw new ArgumentException("Object path required");
   var existing=Find(scene,item.path); if(existing) return existing;
   var segments=item.path.Split('/');
   var parentPath=string.Join("/",segments,0,segments.Length-1);
   Transform parent=null;
   if (segments.Length>1) { var obj=Find(scene,parentPath); if(!obj) throw new Exception("Missing parent: "+parentPath); parent=obj.transform; }
   GameObject go;
   if (!string.IsNullOrEmpty(item.prefab)) {
    if(!item.prefab.StartsWith("Assets/",StringComparison.Ordinal)) throw new ArgumentException("Invalid prefab path");
    var prefab=AssetDatabase.LoadAssetAtPath<GameObject>(item.prefab);
    if(!prefab) throw new Exception("Prefab missing: "+item.prefab);
    go=PrefabUtility.InstantiatePrefab(prefab,scene) as GameObject;
    if(!go) throw new Exception("Prefab instantiate failed: "+item.prefab);
   } else { go=new GameObject(segments[segments.Length-1]); SceneManager.MoveGameObjectToScene(go,scene); }
   Undo.RegisterCreatedObjectUndo(go,"Assemble 2D scene");
   go.name=segments[segments.Length-1]; if(parent) go.transform.SetParent(parent,false);
   if(item.position!=null && item.position.Length>=2) go.transform.localPosition=new Vector3(item.position[0],item.position[1],item.position.Length>2?item.position[2]:0);
   return go;
  }
 }
}
#endif

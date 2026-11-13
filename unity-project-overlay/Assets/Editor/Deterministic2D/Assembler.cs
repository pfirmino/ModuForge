#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
namespace Deterministic2D {
 public static class Assembler {
  public static void Run(string specPath) {
   var spec=SpecIO.Read(specPath);var scene=SceneAccess.Open(spec.scene);
   var issues=new List<Issue>();
   foreach(var item in spec.objects)try {var go=SceneAccess.Ensure(scene,item);Components.Ensure(go,item.components);}catch(Exception ex){issues.Add(new Issue{code="ASSEMBLY_OBJECT",path=item.path,detail=ex.Message});}
   foreach(var reference in spec.references)try{References.Assign(scene,reference);}catch(Exception ex){issues.Add(new Issue{code="ASSEMBLY_REFERENCE",path=reference.objectPath,component=reference.component,property=reference.property,detail=ex.Message});}
   EditorSceneManager.MarkSceneDirty(scene);EditorSceneManager.SaveScene(scene);
   Paths.Save(".artifacts/qa/assembly-execution.json",JsonUtility.ToJson(new Execution{status=issues.Count==0?"PASS":"FAIL",issues=issues.ToArray()},true));
   Debug.Log("ASSEMBLY_EXECUTION " + (issues.Count==0?"PASS":"FAIL")+" issues="+issues.Count);
  }
  [Serializable] public class Execution {public string status;public Issue[] issues;}
 }
}
#endif

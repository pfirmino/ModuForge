#if UNITY_EDITOR
using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
namespace Deterministic2D {
 public static class Validator {
  public static void Run(string specPath) {
   var spec=SpecIO.Read(specPath);var scene=SceneAccess.Open(spec.scene);var issues=new List<Issue>();
   bool objectsOK=true,refsOK=true;
   foreach(var item in spec.objects){
    var go=SceneAccess.Find(scene,item.path);
    if(!go){if(item.required){objectsOK=false;issues.Add(new Issue{code="OBJECT_MISSING",path=item.path});}continue;}
    if(item.components!=null)foreach(var type in item.components)if(!Components.Find(go,type)){objectsOK=false;issues.Add(new Issue{code="COMPONENT_MISSING",path=item.path,component=type});}
    if(!string.IsNullOrEmpty(item.prefab) && PrefabUtility.GetCorrespondingObjectFromSource(go)==null){objectsOK=false;issues.Add(new Issue{code="PREFAB_LINK_MISSING",path=item.path,detail=item.prefab});}
    foreach(var tr in go.GetComponentsInChildren<Transform>(true)) if(GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(tr.gameObject)>0){refsOK=false;issues.Add(new Issue{code="MISSING_SCRIPT",path=item.path,detail="Missing script on "+tr.name});}
   }
   foreach(var reference in spec.references)if(!References.Valid(scene,reference,out var detail)){refsOK=false;issues.Add(new Issue{code="REQUIRED_REFERENCE",path=reference.objectPath,component=reference.component,property=reference.property,detail=detail});}
   var compilation=CompilationStatus.Read();
   var report=new Report{scene=spec.scene,gameobjects=objectsOK?"PASS":"FAIL",references=refsOK?"PASS":"FAIL",compilation=compilation,issues=issues.ToArray()};
   report.status=(!objectsOK||!refsOK||compilation=="FAIL")?"FAIL":compilation=="PASS"?"PASS":"BLOCKED";
   Paths.Save(".artifacts/qa/assembly-report.json",JsonUtility.ToJson(report,true));
   Debug.Log("ASSEMBLY_QA "+report.status+" objects="+report.gameobjects+" references="+report.references+" compilation="+report.compilation+" issues="+issues.Count);
  }
 }
}
#endif

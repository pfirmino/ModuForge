#if UNITY_EDITOR
using System;
using System.IO;
using UnityEngine;
namespace Deterministic2D {
 public static class SpecIO {
  public static AssemblySpec Read(string relative) {
   var spec=JsonUtility.FromJson<AssemblySpec>(File.ReadAllText(Paths.Resolve(relative)));
   if(spec==null || string.IsNullOrWhiteSpace(spec.scene))throw new Exception("Invalid assembly spec");
   if(spec.objects==null)spec.objects=Array.Empty<ObjectSpec>();
   if(spec.references==null)spec.references=Array.Empty<ReferenceSpec>();
   return spec;
  }
 }
}
#endif

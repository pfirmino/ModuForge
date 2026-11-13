#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEditor.Compilation;
using UnityEngine;
namespace Deterministic2D {
 [InitializeOnLoad] public static class CompilationStatus {
  [Serializable] public class State { public string status;public string timestampUtc;public string[] errors; }
  static CompilationStatus(){
   CompilationPipeline.compilationStarted+=_=>Write(new State{status="BLOCKED",timestampUtc=DateTime.UtcNow.ToString("o"),errors=Array.Empty<string>()});
   CompilationPipeline.assemblyCompilationFinished+=(path,messages)=>{
    var state=Load()??new State{status="BLOCKED",errors=Array.Empty<string>()};
    var list=new System.Collections.Generic.List<string>(state.errors??Array.Empty<string>());
    foreach(var m in messages)if(m.type==CompilerMessageType.Error)list.Add(m.file+":"+m.line+" "+m.message);
    state.errors=list.ToArray();state.status=state.errors.Length>0?"FAIL":"BLOCKED";state.timestampUtc=DateTime.UtcNow.ToString("o");Write(state);
   };
   CompilationPipeline.compilationFinished+=_=>{var state=Load()??new State{errors=Array.Empty<string>()};state.status=state.errors!=null&&state.errors.Length>0?"FAIL":"PASS";state.timestampUtc=DateTime.UtcNow.ToString("o");Write(state);};
  }
  static string FilePath=>".artifacts/qa/compilation-status.json";
  static void Write(State state)=>Paths.Save(FilePath,JsonUtility.ToJson(state,true));
  public static State Load(){var p=Paths.Resolve(FilePath);return File.Exists(p)?JsonUtility.FromJson<State>(File.ReadAllText(p)):null;}
  public static string Read(){if(EditorApplication.isCompiling||EditorApplication.isUpdating)return "BLOCKED";var state=Load();return state==null?"BLOCKED":state.status;}
  public static void Report(){var state=Load();Debug.Log("COMPILATION "+Read()+" errors="+(state?.errors?.Length??0));}
 }
}
#endif

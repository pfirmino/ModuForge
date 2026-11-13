#if UNITY_EDITOR
using System;
using System.IO;
using UnityEngine;
namespace Deterministic2D {
 public static class Paths {
  public static string Root => Directory.GetParent(Application.dataPath).FullName;
  public static string Resolve(string relative) {
   if (string.IsNullOrWhiteSpace(relative) || Path.IsPathRooted(relative)) throw new ArgumentException("Project-relative path required");
   var root = Path.GetFullPath(Root + Path.DirectorySeparatorChar);
   var full = Path.GetFullPath(Path.Combine(root, relative));
   if (!full.StartsWith(root, StringComparison.Ordinal)) throw new ArgumentException("Path escapes project: " + relative);
   return full;
  }
  public static void Save(string relative, string contents) {
   var path = Resolve(relative); Directory.CreateDirectory(Path.GetDirectoryName(path));
   File.WriteAllText(path + ".tmp", contents); if (File.Exists(path)) File.Delete(path); File.Move(path + ".tmp", path);
  }
 }
}
#endif

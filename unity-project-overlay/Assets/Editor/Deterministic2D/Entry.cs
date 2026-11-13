#if UNITY_EDITOR
namespace Deterministic2D {
 public static class Entry {
  public static void Assemble() => Assembler.Run(".artifacts/assembly/active.json");
  public static void Validate() => Validator.Run(".artifacts/assembly/active.json");
  public static void Compilation() => CompilationStatus.Report();
 }
}
#endif

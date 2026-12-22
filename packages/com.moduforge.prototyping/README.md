# ModuForge

One installable package for all ModuForge Unity components. Modules contains the categorized M4 gameplay, UI and effects library. PrototypeGrids contains the reusable object
families for paired 2D and 3D blockouts. Runtime/Shaders contains shared
prototype effect shaders. The framework reads templates from this package.
Generated project-owned prefabs and materials live under Assets/ModuForge;
existing prefab paths remain valid. M4 gameplay modules are reused by the relevant workflows.

New Unity projects must use URP. Existing projects can retain their
configured pipeline.

Runtime/Audio contains reusable pointer-triggered one-shot audio and a
signal meter for transient verification. The audio scene workflow chooses
existing project clip assets and mixer routing, and verifies actual pointer
events and audio output in Play Mode. It uses existing Music and SFX groups
where available, or reports a shared Master group with independent source
levels when they are missing.

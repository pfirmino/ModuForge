var scene = UnityEngine.SceneManagement.SceneManager.GetSceneByPath(destination);
if (!scene.isLoaded || scene.isDirty || UnityEditor.EditorApplication.isPlayingOrWillChangePlaymode ||
    UnityEditor.EditorApplication.isCompiling)
    throw new System.InvalidOperationException("Open the saved destination in Edit Mode before configuring it.");
var roots = System.Array.FindAll(scene.GetRootGameObjects(), item => item.name == targetName);
if (roots.Length != 1) throw new System.InvalidOperationException("Expected one target root.");
var target = roots[0];
var asset = "";
if (operation == "sound")
{
    var clip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AudioClip>(resource);
    if (clip == null) throw new System.InvalidOperationException("The existing audio clip is unavailable.");
    UnityEngine.Audio.AudioMixerGroup group = null;
    if (!string.IsNullOrEmpty(mixerPath))
    {
        var mixer = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Audio.AudioMixer>(mixerPath);
        var matches = mixer == null ? new UnityEngine.Audio.AudioMixerGroup[0] : mixer.FindMatchingGroups(groupName);
        var exact = System.Array.FindAll(matches, item => item.name == groupName);
        if (exact.Length != 1) throw new System.InvalidOperationException("Expected one existing mixer group: " + groupName);
        group = exact[0];
    }
    var listeners = new System.Collections.Generic.List<UnityEngine.AudioListener>();
    foreach (var root in scene.GetRootGameObjects())
        foreach (var listener in root.GetComponentsInChildren<UnityEngine.AudioListener>())
            if (listener.isActiveAndEnabled) listeners.Add(listener);
    if (listeners.Count > 1)
        throw new System.InvalidOperationException("Expected exactly one active AudioListener.");
    if (listeners.Count == 0)
    {
        var camera = UnityEngine.Camera.main;
        if (camera == null || camera.gameObject.scene != scene)
            throw new System.InvalidOperationException("The target scene needs a main camera for its AudioListener.");
        var listener = camera.GetComponent<UnityEngine.AudioListener>();
        if (listener == null) listener = camera.gameObject.AddComponent<UnityEngine.AudioListener>();
        listener.enabled = true;
    }
    var source = target.GetComponent<UnityEngine.AudioSource>();
    if (source == null) source = target.AddComponent<UnityEngine.AudioSource>();
    source.clip = clip;
    source.playOnAwake = true;
    source.loop = loop;
    source.volume = amount;
    source.spatialBlend = 0f;
    source.mute = false;
    source.outputAudioMixerGroup = group;
    asset = resource;
}
else if (operation == "particles")
{
    if (target.GetComponentInChildren<UnityEngine.ParticleSystem>(true) != null)
        throw new System.InvalidOperationException("The requested object already has a particle system.");
    var burstType = System.Type.GetType("ModuForge.Effects.ParticleBurst.ParticleBurst, ModuForge.Effects.ParticleBurst");
    if (burstType == null) throw new System.InvalidOperationException("Install the ModuForge particle burst package.");
    var effect = new UnityEngine.GameObject("Prototype Particles");
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(effect, scene);
    effect.transform.SetParent(target.transform, false);
    var particle = effect.AddComponent<UnityEngine.ParticleSystem>();
    particle.Stop(true, UnityEngine.ParticleSystemStopBehavior.StopEmittingAndClear);
    var main = particle.main;
    main.playOnAwake = false;
    main.loop = false;
    main.duration = 1f;
    main.startLifetime = 0.75f;
    main.startSpeed = 1f;
    main.startSize = 0.2f;
    UnityEngine.ColorUtility.TryParseHtmlString(color, out var tint);
    main.startColor = tint;
    var emission = particle.emission;
    emission.enabled = false;
    var renderer = effect.GetComponent<UnityEngine.ParticleSystemRenderer>();
    var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
    renderer.sharedMaterial = pipeline == null
        ? UnityEditor.AssetDatabase.GetBuiltinExtraResource<UnityEngine.Material>("Default-Particle.mat")
        : UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Material>(
            "Packages/com.unity.render-pipelines.universal/Runtime/Materials/ParticlesUnlit.mat");
    if (renderer.sharedMaterial == null || !renderer.sharedMaterial.shader.isSupported)
        throw new System.InvalidOperationException("Particle renderer material is unavailable for the active pipeline.");
    var burst = effect.AddComponent(burstType);
    var serialized = new UnityEditor.SerializedObject(burst);
    serialized.FindProperty("particleCount").intValue = (int)amount;
    serialized.ApplyModifiedPropertiesWithoutUndo();
}
else if (operation == "material" || operation == "shader")
{
    var renderer = target.GetComponent<UnityEngine.Renderer>();
    if (renderer == null || renderer.sharedMaterial == null || renderer.sharedMaterials.Length != 1)
        throw new System.InvalidOperationException("Expected one colorable renderer and material.");
    if (UnityEditor.AssetDatabase.LoadMainAssetAtPath(materialPath) != null || System.IO.File.Exists(materialPath))
        throw new System.InvalidOperationException("Choose an unused material asset path.");
    UnityEngine.ColorUtility.TryParseHtmlString(color, out var tint);
    var material = CloneSurfaceMaterial(renderer.sharedMaterial, operation == "material" && RequiresUrpLit(renderer));
    if (operation == "shader")
    {
        var shader = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Shader>(resource);
        if (shader == null || !shader.isSupported || UnityEditor.ShaderUtil.ShaderHasError(shader))
            throw new System.InvalidOperationException("The prototype shader is unavailable or did not compile.");
        material.shader = shader;
    }
    if (!material.HasProperty("_Color") && !material.HasProperty("_BaseColor"))
        throw new System.InvalidOperationException("The material has no color property.");
    material.color = tint;
    UnityEditor.AssetDatabase.CreateAsset(material, materialPath);
    renderer.sharedMaterial = material;
    asset = materialPath;
}
else if (operation == "animation")
{
    var animation = target.GetComponent<UnityEngine.Animation>();
    if (target.GetComponent<UnityEngine.Animator>() != null)
        throw new System.InvalidOperationException("The target already has an Animator.");
    var existingClip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AnimationClip>(resource);
    if (animation != null || existingClip != null)
    {
        if (animation == null || existingClip == null || animation.clip != existingClip ||
            !existingClip.legacy || UnityEngine.Mathf.Abs(existingClip.length - amount) > 0.01f ||
            existingClip.wrapMode != (loop ? UnityEngine.WrapMode.Loop : UnityEngine.WrapMode.Once))
            throw new System.InvalidOperationException("An unrelated animation or destination clip already exists.");
        var curve = UnityEditor.AnimationUtility.GetEditorCurve(existingClip,
            UnityEditor.EditorCurveBinding.FloatCurve("", typeof(UnityEngine.Transform), "m_LocalPosition.y"));
        if (curve == null || UnityEngine.Mathf.Abs(curve.Evaluate(loop ? amount/2f : amount) - curve.Evaluate(0f) - distance) > 0.01f)
            throw new System.InvalidOperationException("The existing animation does not match the requested movement.");
    }
    else
    {
        var clip = new UnityEngine.AnimationClip();
        clip.legacy = true;
        clip.wrapMode = loop ? UnityEngine.WrapMode.Loop : UnityEngine.WrapMode.Once;
        var y = target.transform.localPosition.y;
        clip.SetCurve("", typeof(UnityEngine.Transform), "localPosition.y",
            UnityEngine.AnimationCurve.Linear(0f, y, amount, y + distance));
        if (loop)
            clip.SetCurve("", typeof(UnityEngine.Transform), "localPosition.y",
                new UnityEngine.AnimationCurve(new UnityEngine.Keyframe(0f, y),
                    new UnityEngine.Keyframe(amount / 2f, y + distance), new UnityEngine.Keyframe(amount, y)));
        UnityEditor.AssetDatabase.CreateAsset(clip, resource);
        animation = target.AddComponent<UnityEngine.Animation>();
        animation.clip = clip;
        animation.AddClip(clip, clip.name);
        animation.playAutomatically = true;
        animation.wrapMode = clip.wrapMode;
    }
    asset = resource;
}
else throw new System.InvalidOperationException("Unsupported prototype operation.");
UnityEditor.EditorUtility.SetDirty(target);
UnityEditor.PrefabUtility.RecordPrefabInstancePropertyModifications(target);
UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
if (!UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene))
    throw new System.InvalidOperationException("Could not save the requested scene.");
return new { saved = true, asset };

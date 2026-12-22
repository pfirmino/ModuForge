using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ModuForge.Gameplay.Primitives3D
{
    public static class PhysicsPrimitives3D
    {
        private const string UrpMaterial = "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Lit.mat";

        public static GameObject CreateCube(Material material = null) => Create(PrimitiveType.Cube, material);
        public static GameObject CreateSphere(Material material = null) => Create(PrimitiveType.Sphere, material);

        private static GameObject Create(PrimitiveType shape, Material material)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Create physics primitives in Edit Mode.");
            var pipeline = GraphicsSettings.currentRenderPipeline;
            if (material == null && pipeline != null)
            {
                if (pipeline.GetType().FullName == "UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset")
                    material = AssetDatabase.LoadAssetAtPath<Material>(UrpMaterial);
                if (material == null)
                    throw new InvalidOperationException("Supply a material compatible with the active render pipeline.");
            }

            var obj = GameObject.CreatePrimitive(shape);
            Undo.RegisterCreatedObjectUndo(obj, "Create physics " + shape.ToString().ToLowerInvariant());
            if (material != null) obj.GetComponent<MeshRenderer>().sharedMaterial = material;
            obj.AddComponent<Rigidbody>();
            return obj;
        }
    }
}

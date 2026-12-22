using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;

namespace ModuForge.Gameplay.Primitives2D
{
    public static class PhysicsPrimitives2D
    {
        private const string SpriteFolder = "Packages/com.moduforge.prototyping/Modules/2d/gameplay/physics/com.moduforge.gameplay.primitives2d/Runtime/Sprites/";
        private const string UrpMaterial = "Packages/com.unity.render-pipelines.universal/Runtime/Materials/Sprite-Unlit-Default.mat";

        public static GameObject CreateSquare(Material material = null) => Create(false, material);
        public static GameObject CreateCircle(Material material = null) => Create(true, material);

        private static GameObject Create(bool circle, Material material)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
                throw new InvalidOperationException("Create physics primitives in Edit Mode.");
            string shape = circle ? "Circle" : "Square";
            var sprite = AssetDatabase.LoadAssetAtPath<Sprite>(SpriteFolder + shape + ".png");
            if (sprite == null) throw new InvalidOperationException("Missing ModuForge " + shape + " sprite.");
            var pipeline = GraphicsSettings.currentRenderPipeline;
            if (material == null && pipeline != null)
            {
                if (pipeline.GetType().FullName == "UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset")
                    material = AssetDatabase.LoadAssetAtPath<Material>(UrpMaterial);
                if (material == null)
                    throw new InvalidOperationException("Supply a sprite material compatible with the active render pipeline.");
            }

            var root = new GameObject(shape);
            Undo.RegisterCreatedObjectUndo(root, "Create physics " + shape.ToLowerInvariant());
            var renderer = root.AddComponent<SpriteRenderer>();
            renderer.sprite = sprite;
            if (material != null) renderer.sharedMaterial = material;
            var bounds = sprite.bounds;
            if (circle)
            {
                var collider = root.AddComponent<CircleCollider2D>();
                collider.radius = Mathf.Min(bounds.extents.x, bounds.extents.y);
                collider.offset = bounds.center;
            }
            else
            {
                var collider = root.AddComponent<BoxCollider2D>();
                collider.size = bounds.size;
                collider.offset = bounds.center;
            }
            root.AddComponent<Rigidbody2D>();
            return root;
        }
    }
}

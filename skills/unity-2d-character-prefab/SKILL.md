---
name: unity-2d-character-prefab
description: Create, configure, validate, and save reusable Unity 2D character prefabs using the Unity CLI, live Editor/LiveLink commands when available, and an Editor-script fallback when the Editor is closed or a command is unavailable. Use when implementing player, enemy, or NPC characters with a shared Character component and independent role controllers.
---

# Unity 2D Character Prefab Builder

## Goal and required architecture

Create a reusable 2D character prefab with this composition:

- `SpriteRenderer` — renders the character sprite.
- `CapsuleCollider2D` — 2D collision shape; configure direction and size for the art.
- `Rigidbody2D` — the character's 2D physics body. Do not use 3D `Rigidbody` or `CapsuleCollider`.
- `Character` — shared state, animation, facing, and visual-update owner.
- One or more independent role controllers, such as `PlayerController`, `EnemyController`, and `NPCController`. Controllers inherit from `MonoBehaviour`, **not** from `Character`; each obtains the shared component with `GetComponent<Character>()`.
- For player-controlled characters, `PlayerInput` from the Input System package. Enemies/NPCs generally do not need `PlayerInput` unless the design explicitly requires it.

The shared `Character` owns character state and visual/animation updates. Controllers translate their source of intent into a small input-data value and pass it to `Character`. Keep movement/state decisions in `Character`, and role-specific decision-making in controllers. Components can be enabled/disabled to switch roles without replacing the shared character component. If multiple controllers can be enabled at once, define an explicit priority/ownership rule so they do not fight over the same character.

## 1. Inspect the project before changing it

Run commands from the Unity project root. Do not assume command flags or pipeline commands are identical across Unity CLI versions.

```bash
unity --version
unity --help
unity status
unity pipeline list
```

- `unity status` is the primary check for a connected Editor. Look for a `ready` Editor and verify its project path/version.
- If multiple Editors are running, pass `--project-path "$PROJECT_ROOT"` to every Editor-driving command.
- `unity pipeline list` helps confirm the project's Pipeline endpoint is running.
- `unity command` lists commands exposed by the connected Editor. `unity list` can list registered tools/commands in CLI versions that support it. Use `--help` on any uncertain command.
- Inspect current scene/hierarchy and existing prefabs/scripts before creating duplicates. Use the exact command names exposed by the installed project, for example `get_scene_hierarchy`, `find_gameobjects`, `create_gameobject`, and `add_component` when listed.

Example environment:

```bash
PROJECT_ROOT="$(pwd)"
unity status
unity command --project-path "$PROJECT_ROOT"
```

The exact syntax for listing commands varies between CLI releases. If `unity command --help` says the command takes a subcommand rather than accepting no arguments, follow that installed version's help. Never assume a command exists just because it appears in an example for a different Pipeline package version.

## 2. Choose the execution path: live Editor / LiveLink or closed Editor

### Path A — Editor is open and reachable (preferred)

When `unity status` reports a ready Editor connected to this project, use the live Unity CLI/Pipeline capabilities rather than hand-editing `.unity` or `.prefab` YAML.

1. Confirm the target project and active scene.
2. Query the available command schema before calling commands:

   ```bash
   unity status
   unity command --project-path "$PROJECT_ROOT"
   unity list --project-path "$PROJECT_ROOT"
   ```

   Use only forms supported by the installed CLI. If `unity list` is not available, use `unity command` and its help.

3. Prefer the exposed live commands to create/inspect GameObjects and add components. Common Pipeline command names in some versions include `create_gameobject`, `find_gameobjects`, `get_scene_hierarchy`, `set_transform`, and `add_component`; verify the current command names and argument schemas first.
4. For a persistent **prefab asset**, inspect whether the installed Editor exposes prefab creation/saving commands. If it does, use those exact commands and verify the saved asset path.
5. If the live command surface cannot save a prefab asset, use the Editor automation fallback in section 4. The live Editor can execute already-compiled project Editor methods through `unity command eval` when `eval` is exposed. Create the Editor script on disk first, wait for Unity to recompile it, then call the static method through `eval`. Do not try to call a method before the assembly has compiled.
6. Verify the resulting prefab and scene state through the CLI hierarchy/asset inspection tools and, where possible, reopen/instantiate the prefab to confirm its components.

Example of a live command pattern (argument schemas are version-dependent; inspect them first):

```bash
unity command get_scene_hierarchy --project-path "$PROJECT_ROOT"
unity command create_gameobject --help
unity command add_component --help
```

Some CLI builds accept the command name after `unity command` and some expose additional schema details with `unity list`. Do not copy guessed JSON arguments. Follow the exact schema reported by the running Editor.

### Path B — Editor is closed or not reachable

If `unity status` does not show a reachable Editor for the project:

1. Do not issue live `unity command ...` calls and do not treat a failed live command as evidence that the project is broken.
2. Create or update ordinary C# source files under `Assets/Scripts/Characters/` and Editor-only automation under `Assets/Editor/` using filesystem tools.
3. To create a prefab, use Unity Editor APIs (`PrefabUtility.SaveAsPrefabAsset`) from an Editor script. A `.prefab` asset is not a runtime object and should not be authored by guessing Unity YAML.
4. Run the Editor in batch mode with the project's installed Unity Editor executable and `-projectPath`, `-batchmode`, `-quit`, `-executeMethod Namespace.Class.Method`, and `-logFile` to execute the automation method. Check the process exit code and log. Example (replace the executable path with the project's installed Editor):

   ```bash
   "$UNITY_EDITOR" -batchmode -quit \
     -projectPath "$PROJECT_ROOT" \
     -executeMethod Game.Editor.CharacterPrefabBuilder.BuildPlayerPrefab \
     -logFile "$PROJECT_ROOT/character-prefab-build.log"
   ```

5. If batch mode cannot run because another Editor has the project open or a package/import is still compiling, stop and diagnose the log rather than running concurrent Editors against the same project.
6. If interactive verification is useful, open the project using `unity open "$PROJECT_ROOT"` and then switch to Path A after `unity status` reports it ready.

The CLI's Editor-control commands depend on the Unity Pipeline package (`com.unity.pipeline`) being installed and active. If missing, explain that live control is unavailable; do not claim LiveLink worked. Use `unity pipeline install` only when appropriate for the project's CLI/version and with the user's project changes in mind.

## 3. Required scripts and examples

Adapt namespaces, folder conventions, Input Actions asset names, sprite references, and existing project patterns. Before creating a new class, search the project for existing `Character`, controller, input, animation, and health/state systems. Reuse or carefully migrate existing code instead of creating duplicate class names.

### 3.1 Shared input data and Character component

Example minimal architecture. This sample intentionally separates input intent from character state and presentation; extend it to fit the project's movement model and animation setup.

```csharp
using UnityEngine;

namespace Game.Characters
{
    public enum CharacterState
    {
        Idle,
        Moving,
        Jumping,
        Attacking,
        Hurt,
        Dead
    }

    public struct CharacterInputData
    {
        public Vector2 Move;
        public bool JumpPressed;
        public bool AttackPressed;

        public CharacterInputData(Vector2 move, bool jumpPressed, bool attackPressed)
        {
            Move = Vector2.ClampMagnitude(move, 1f);
            JumpPressed = jumpPressed;
            AttackPressed = attackPressed;
        }
    }

    [RequireComponent(typeof(SpriteRenderer), typeof(CapsuleCollider2D), typeof(Rigidbody2D))]
    public class Character : MonoBehaviour
    {
        [SerializeField] private SpriteRenderer spriteRenderer;
        [SerializeField] private Animator animator;
        [SerializeField] private float moveSpeed = 5f;

        private Rigidbody2D body;
        private CharacterState state = CharacterState.Idle;
        private CharacterInputData currentInput;

        public CharacterState State => state;
        public Rigidbody2D Body => body;

        private void Reset()
        {
            spriteRenderer = GetComponent<SpriteRenderer>();
        }

        private void Awake()
        {
            body = GetComponent<Rigidbody2D>();
            if (spriteRenderer == null) spriteRenderer = GetComponent<SpriteRenderer>();
        }

        // Controllers submit intent; Character owns movement and state updates.
        public void ApplyInput(CharacterInputData input)
        {
            currentInput = input;
        }

        private void FixedUpdate()
        {
            if (state == CharacterState.Dead || state == CharacterState.Hurt) return;

            Vector2 velocity = body.linearVelocity; // Unity 6; use body.velocity on older supported versions.
            velocity.x = currentInput.Move.x * moveSpeed;
            body.linearVelocity = velocity;
        }

        private void Update()
        {
            UpdateState();
            UpdateVisuals();
            // Consume one-frame inputs here or in a dedicated action queue so they aren't repeated.
            currentInput.JumpPressed = false;
            currentInput.AttackPressed = false;
        }

        private void UpdateState()
        {
            if (state == CharacterState.Dead || state == CharacterState.Hurt) return;
            state = Mathf.Abs(currentInput.Move.x) > 0.01f
                ? CharacterState.Moving
                : CharacterState.Idle;
        }

        private void UpdateVisuals()
        {
            if (spriteRenderer != null && Mathf.Abs(currentInput.Move.x) > 0.01f)
                spriteRenderer.flipX = currentInput.Move.x < 0f;

            if (animator != null)
            {
                animator.SetFloat("MoveSpeed", Mathf.Abs(currentInput.Move.x));
                animator.SetInteger("State", (int)state);
            }
        }

        public void SetState(CharacterState nextState)
        {
            state = nextState;
        }
    }
}
```

Notes:
- `Rigidbody2D.linearVelocity` is used for Unity 6. If the project's actual Unity API version uses `Rigidbody2D.velocity`, adapt to the installed version and compile-check.
- Production code should model jump/attack as edge-triggered events or queued commands; the sample only illustrates data flow.
- Ensure animation parameter names match the Animator Controller, or create the controller/parameters before wiring the component.
- Consider making state transitions explicit rather than allowing every input update to overwrite special states.

### 3.2 PlayerController — PlayerInput feeds Character

Use the Input System package's `PlayerInput` component and a project-owned Input Actions asset. Prefer the project's existing action map and naming convention. `PlayerInput` should be configured with the correct Actions asset, default action map (for example `Gameplay`), and notification behavior. Do not assume an Input Actions asset exists or create a blank reference that leaves the component unusable.

Example using `PlayerInput` with Unity Events or Send Messages configured to call these methods (method names must match the selected notification behavior):

```csharp
using UnityEngine;
using UnityEngine.InputSystem;

namespace Game.Characters
{
    [RequireComponent(typeof(PlayerInput))]
    public class PlayerController : MonoBehaviour
    {
        [SerializeField] private Character character;
        private PlayerInput playerInput;
        private Vector2 move;
        private bool jumpPressed;
        private bool attackPressed;

        private void Awake()
        {
            character = GetComponent<Character>();
            playerInput = GetComponent<PlayerInput>();
            if (character == null)
                Debug.LogError("PlayerController requires Character on the same GameObject.", this);
        }

        // Wire these to InputAction callbacks / PlayerInput Unity Events.
        public void OnMove(InputAction.CallbackContext context) => move = context.ReadValue<Vector2>();
        public void OnJump(InputAction.CallbackContext context)
        {
            if (context.performed) jumpPressed = true;
        }
        public void OnAttack(InputAction.CallbackContext context)
        {
            if (context.performed) attackPressed = true;
        }

        private void Update()
        {
            if (character == null || !enabled) return;
            character.ApplyInput(new CharacterInputData(move, jumpPressed, attackPressed));
            jumpPressed = false;
            attackPressed = false;
        }
    }
}
```

If using `PlayerInput`'s **Send Messages** behavior, callbacks often use `InputValue` and names such as `OnMove(InputValue value)` rather than `InputAction.CallbackContext`. Match the callback signature to the configured notification behavior; don't mix the two patterns.

### 3.3 EnemyController — AI generates the same input data

```csharp
using UnityEngine;

namespace Game.Characters
{
    public class EnemyController : MonoBehaviour
    {
        [SerializeField] private Character character;
        [SerializeField] private Transform target;
        [SerializeField] private float stopDistance = 0.5f;

        private void Awake() => character = GetComponent<Character>();

        private void Update()
        {
            if (character == null || target == null) return;
            float dx = target.position.x - transform.position.x;
            float direction = Mathf.Abs(dx) <= stopDistance ? 0f : Mathf.Sign(dx);
            var aiInput = new CharacterInputData(new Vector2(direction, 0f), false, false);
            character.ApplyInput(aiInput);
        }
    }
}
```

For more complex behavior, separate sensing/decision-making into an AI controller or state machine, then convert its decisions into `CharacterInputData`. The `EnemyController` must not duplicate the Character's movement, animation, or state implementation.

### 3.4 NPCController — extensible behavior beyond enemies

```csharp
using UnityEngine;

namespace Game.Characters
{
    public class NPCController : MonoBehaviour
    {
        [SerializeField] private Character character;

        protected virtual void Awake() => character = GetComponent<Character>();

        protected virtual void Update()
        {
            if (character == null) return;
            // Default NPC is stationary. Derived merchant/dialogue/follower controllers
            // can submit movement or other intent through the same shared input contract.
            character.ApplyInput(new CharacterInputData(Vector2.zero, false, false));
        }

        protected Character SharedCharacter => character;
    }
}
```

Derived NPC classes may implement merchant, dialogue, follower, companion, or scripted-event behavior. They should remain independent `MonoBehaviour` components and interact with `Character` through its public API, not inherit from `Character`.

## 4. Editor automation fallback: create a prefab asset safely

Use this path when the Editor is closed, when live commands cannot save prefab assets, or when exact component configuration is easier through the Unity API. Place the following script under `Assets/Editor/CharacterPrefabBuilder.cs`. Change namespaces and input-action asset path to match the project. The script creates a root object with the shared components and saves a prefab; it deliberately does not invent a PlayerInput actions asset.

```csharp
#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.InputSystem;
using Game.Characters;

namespace Game.Editor
{
    public static class CharacterPrefabBuilder
    {
        private const string OutputFolder = "Assets/Prefabs/Characters";
        private const string PrefabPath = OutputFolder + "/PlayerCharacter.prefab";
        private const string InputActionsPath = "Assets/Input/PlayerInputActions.inputactions";

        public static void BuildPlayerPrefab()
        {
            if (!Directory.Exists(OutputFolder))
                Directory.CreateDirectory(OutputFolder);

            var actions = AssetDatabase.LoadAssetAtPath<InputActionAsset>(InputActionsPath);
            if (actions == null)
                Debug.LogWarning($"No InputActionAsset found at {InputActionsPath}. The prefab will need its PlayerInput Actions assigned before gameplay.");

            var root = new GameObject("PlayerCharacter");
            try
            {
                var sprite = root.AddComponent<SpriteRenderer>();
                // Assign a sprite only if the project has a known, valid asset path.
                sprite.sortingOrder = 1;

                var body = root.AddComponent<Rigidbody2D>();
                body.bodyType = RigidbodyType2D.Dynamic;
                body.freezeRotation = true;
                body.gravityScale = 3f;
                body.collisionDetectionMode = CollisionDetectionMode2D.Continuous;

                var capsule = root.AddComponent<CapsuleCollider2D>();
                capsule.direction = CapsuleDirection2D.Vertical;
                capsule.size = new Vector2(0.7f, 1.8f);

                root.AddComponent<Character>();
                var player = root.AddComponent<PlayerController>();
                var playerInput = root.AddComponent<PlayerInput>();
                playerInput.defaultActionMap = "Gameplay";
                if (actions != null) playerInput.actions = actions;

                PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                Debug.Log($"Created character prefab at {PrefabPath}");
            }
            finally
            {
                Object.DestroyImmediate(root);
            }

            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
        }

        public static void BuildEnemyPrefab()
        {
            if (!Directory.Exists(OutputFolder)) Directory.CreateDirectory(OutputFolder);
            var root = new GameObject("EnemyCharacter");
            try
            {
                root.AddComponent<SpriteRenderer>();
                var body = root.AddComponent<Rigidbody2D>();
                body.freezeRotation = true;
                body.gravityScale = 3f;
                var capsule = root.AddComponent<CapsuleCollider2D>();
                capsule.direction = CapsuleDirection2D.Vertical;
                capsule.size = new Vector2(0.7f, 1.8f);
                root.AddComponent<Character>();
                root.AddComponent<EnemyController>();
                PrefabUtility.SaveAsPrefabAsset(root, OutputFolder + "/EnemyCharacter.prefab");
            }
            finally { Object.DestroyImmediate(root); }
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();
        }
    }
}
#endif
```

Important adjustments before executing:

- Ensure the Input System package is installed and `using UnityEngine.InputSystem;` compiles. If it is not installed, inspect `Packages/manifest.json` and use the project's supported package workflow; don't silently add a dependency without checking project conventions.
- Ensure the namespace/class names in `using Game.Characters;` match the actual source files.
- `PlayerInput`'s `defaultActionMap` must match an action map that actually exists in the assigned `.inputactions` asset. Add explicit action-map/action validation if the project uses different names.
- Assign a real sprite asset and Animator Controller through serialized fields or a project-specific builder if required. Do not leave placeholders and report the prefab as gameplay-ready.
- If `Character` or a controller has `[RequireComponent]`, account for Unity automatically adding required components.
- Add/remove controllers only according to the requested prefab role. Enemy and NPC prefabs should not accidentally get `PlayerInput` by default.

### Running the fallback with a closed Editor

After writing the script, run the Editor batch-mode command from section 2B using the exact Unity Editor executable for the project. Example variable setup on Linux:

```bash
PROJECT_ROOT="$(pwd)"
UNITY_EDITOR="/path/to/Unity/Hub/Editor/<version>/Editor/Unity"
"$UNITY_EDITOR" -batchmode -quit \
  -projectPath "$PROJECT_ROOT" \
  -executeMethod Game.Editor.CharacterPrefabBuilder.BuildPlayerPrefab \
  -logFile "$PROJECT_ROOT/character-prefab-build.log"
```

The `-executeMethod` target must be a public static method in an Editor-compiled assembly. Wait for script compilation/import to finish; inspect the log for compiler errors. If source files were created immediately before this call and the Editor hasn't imported them yet, first allow an import/compile pass, then execute the method.

### Running the fallback with a live Editor

1. Write the Editor script and wait until Unity recompiles successfully.
2. Check `unity status` and inspect whether `eval` is exposed:

   ```bash
   unity command --project-path "$PROJECT_ROOT"
   unity command eval --help
   ```

3. If supported, invoke the already-compiled method using the syntax advertised by that version, for example:

   ```bash
   unity command eval 'Game.Editor.CharacterPrefabBuilder.BuildPlayerPrefab();' --project-path "$PROJECT_ROOT"
   ```

4. Verify the prefab exists and inspect its components. If `eval` is absent or the signature differs, use a supported prefab command or a controlled Editor automation path; don't improvise undocumented flags.

## 5. Component configuration checklist

### Every character prefab

- `Transform`: root position at a sensible origin; apply scale intentionally (prefer `1,1,1` and size colliders in local units).
- `SpriteRenderer`: correct sprite, sorting layer/order, material, and flip behavior.
- `CapsuleCollider2D`: vertical/horizontal direction as appropriate; fit to the sprite without excessive overlap. Check `isTrigger` intentionally.
- `Rigidbody2D`: appropriate `Body Type`, `Gravity Scale`, `Collision Detection`, `Interpolate`, and constraints. For a typical platformer use Dynamic, freeze Z rotation, and test gravity/grounding. Do not use 3D physics components.
- `Character`: serialized references assigned or safely discovered in `Awake`; state/animation updates centralized here.
- Animator/animation assets: assign only valid assets and verify parameter names.

### Player prefab

- `PlayerInput` component exists.
- Input System package is installed and enabled.
- `PlayerInput.actions` points to the intended `.inputactions` asset.
- `defaultActionMap` matches a real action map; notification behavior matches callback signatures.
- Move/jump/attack actions exist and use correct bindings/control schemes.
- `PlayerController` is on the same GameObject as `Character` and `PlayerInput`, calls `GetComponent<Character>()`, and passes `CharacterInputData`.

### Enemy prefab

- `EnemyController` is independent of `Character` and gets it via `GetComponent<Character>()`.
- AI/sensing dependencies are assigned or handled safely when null.
- AI submits the same `CharacterInputData` interface used by player control.
- No `PlayerInput` unless explicitly requested.

### NPC prefab

- `NPCController` is independent of `Character` and gets it via `GetComponent<Character>()`.
- Extension points support merchant/dialogue/follower logic without duplicating movement/state code.
- No `PlayerInput` unless explicitly requested.

## 6. Role switching and multiple behaviors

For a partner character that can switch between NPC and player-controlled modes, keep one `Character` component and enable exactly the controller(s) intended to own input at a given time. A simple coordinator can switch modes:

```csharp
using UnityEngine;
using Game.Characters;

public class CharacterRoleSwitcher : MonoBehaviour
{
    [SerializeField] private PlayerController playerController;
    [SerializeField] private NPCController npcController;

    public void SetPlayerMode(bool playerMode)
    {
        if (playerController != null) playerController.enabled = playerMode;
        if (npcController != null) npcController.enabled = !playerMode;
    }
}
```

If more than one behavior must remain active, introduce a single input-arbitration layer (priority, channel, or command queue) so multiple controllers do not overwrite each other's `Character.ApplyInput` values every frame. Enabling/disabling `PlayerController` should also enable/disable `PlayerInput` or its action map if necessary, depending on the desired device behavior.

## 7. Validation and acceptance criteria

Do not declare success just because a command returned zero. Verify the actual asset and script state.

1. **Compilation:** run the project's available Unity compilation/test workflow; inspect Console/log errors. Use the installed CLI's help and available `run_tests` command rather than guessing flags.
2. **Prefab existence:** confirm `Assets/Prefabs/Characters/PlayerCharacter.prefab` (and any requested role prefabs) exists.
3. **Prefab contents:** verify required components are on the root; `Character` and the controller are present; player has `PlayerInput`; enemy/NPC do not unless requested.
4. **References:** confirm sprite, actions asset, action map, Animator, and other required references are valid; explicitly report any intentionally unassigned references.
5. **Physics:** ensure only 2D physics components are used; collider fits the sprite and Rigidbody2D configuration matches the game.
6. **Architecture:** controller classes inherit from `MonoBehaviour`, not `Character`; each calls `GetComponent<Character>()`; role logic submits data to `Character` rather than implementing its own shared movement/visual logic.
7. **Runtime smoke test:** instantiate the prefab in a test scene or use the project's test harness. Verify movement, facing, collision/grounding, animation parameters, and player input. Test switching controllers on/off and confirm there is no competing input source.
8. **Persistence:** save assets/scene only when appropriate and confirm changes with Git diff. Do not hand-edit Unity serialized YAML when Editor APIs are available.

## 8. Troubleshooting rules

- `unity status` has no ready Editor: use the closed-Editor path; do not keep retrying live commands.
- Live commands fail with unknown command/argument: query the installed command list/schema and adapt; do not assume the docs match the installed `com.unity.pipeline` version.
- `eval` missing: use the available Editor command or batch-mode Editor automation.
- Compile errors after adding `PlayerInput`: verify Input System package presence, asmdef references, namespace, and API version.
- Prefab has missing scripts: check compilation errors and assembly definitions before saving again.
- Prefab saves but isn't gameplay-ready: validate sprite/action/Animator references and runtime behavior; report gaps honestly.
- Multiple controllers overwrite each other: add arbitration or ensure only one input-producing controller is enabled.
- Avoid directly editing `.prefab`/`.unity` YAML by hand, and never assume runtime `GameObject` creation alone creates a reusable prefab asset.

## 9. Reference docs

Use official docs matching the installed Unity/CLI version whenever possible:

- Unity CLI overview: https://docs.unity.com/en-us/unity-cli
- Unity CLI reference: https://docs.unity.com/en-us/unity-cli/unity-cli-reference
- Unity CLI live Editor integration skill/reference: https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/SKILL.md
- Advanced live Editor integration notes: https://github.com/Unity-Technologies/skills/blob/main/skills/unity-cli/references/integration-advanced.md
- Unity 6 Editor command-line arguments: https://docs.unity.cn/6000.0/Documentation/Manual/EditorCommandLineArguments.html
- Input System package manual: https://docs.unity3d.com/Packages/com.unity.inputsystem@1.11/manual/Components.html
- PrefabUtility API: https://docs.unity3d.com/ScriptReference/PrefabUtility.html

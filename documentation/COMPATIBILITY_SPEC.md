# Compatibility specification

Version: 0.1 | 2026-12-08 | Living specification

## Requirements
The agent must inspect actual interfaces and local module documentation before proposing wiring. A deterministic checker must reject unsupported connections before mutation. No global registry is needed: construct a temporary dependency graph from selected modules and recursively discovered dependencies.

Check contract names and versions, parameter types/ranges, Unity and package versions, required components, event payloads, ownership of transforms/physics/input, execution lifecycle, coordinate systems and explicit conflicts. Reject missing dependencies, ambiguous providers, cycles without an approved lifecycle rule and unknown compatibility. Do not treat successful compilation as sufficient compatibility.

## Example
A wall-run module requires a character motor and wall detector; it must not independently overwrite velocity if the motor owns movement. A jump module must use the same motor contract and documented transition rules. Resolve dependencies before scene mutation.

## Output contract
Return status compatible/incompatible/unknown, selected paths and versions, graph edges, violations and proposed assembly order. Unknown blocks execution unless user chooses a supported alternative or authorizes module development.

## Tests
Fixtures for compatible pairs, missing providers, version mismatch, duplicate ownership, invalid ranges and dependency cycles. Verify no mutation occurs on failed preflight. Contract format and version resolver are implementation decisions for M2.

## CharacterEditorPackage grounded ability host

The Unity preflight resolves the ability's actual compiled component and
checks that it derives from the package's
`GroundedControllerAbilityModule`. The selected host must have exactly one
`GroundedCharacterController` with its `ControlledCapsuleCollider` and
ability manager references assigned. Find the host by exact hierarchy
path or unique tag. Missing or ambiguous targets and unsaved scene
changes leave compatibility unknown.

For an OpenCode request, give the scene asset path and target, such as
`host /player in Assets/Scenes/Level1.unity`. The preflight reads saved
scene state in a Unity preview. A compatible receipt verifies the host
contract. For an explicit write request, the host recipe supports an editable
regular prefab outside CharacterEditorPackage. It appends the selected
module prefab to the manager's serialized `m_AbilitySlots`, leaving the
manager to instantiate and initialize it at runtime. The recipe refuses
conflicting modules of the same type, preserves other slots and their
order, and verifies persistence by rereading the prefab. Repeating an
already registered request is read-only. Scene hosts are supported
by preflight only.

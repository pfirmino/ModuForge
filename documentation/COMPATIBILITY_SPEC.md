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

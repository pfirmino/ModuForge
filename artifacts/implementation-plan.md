# M3 unattended playable slice

Build a small 2D side-scrolling scene on a disposable path in TubbyNinja.
The player moves, jumps one obstacle and reaches the exit. Use existing
player, platform, camera, session and exit assets. Keep original scenes,
prefabs, scripts and project settings outside the write scope.

- [x] Verify the selected prefab root components, compiled scripts and
  serialized reference types before dispatching assembly.
- [x] Accept a goal and disposable destination through normal local
  OpenCode. Discover the reviewed contract in the destination folder and hand only
  verified assets and bindings to the assembly stage.
- [x] Build in an isolated scene, independently verify saved references,
  and save only the requested output. Record receipts and stop on errors.
- [x] Exercise movement, jump, camera follow and exit completion in Play
  Mode. Restore the previous Editor state and report the runtime result.
- [x] Repeat from a second blank fixture and confirm a missing dependency
  stops before any write. Compare the protected asset hashes.

The reviewed TubbyNinja recipe uses the destination folder's
`.m3.json` contract for exact source assets. Unity inspects those assets
before any write. The router then runs isolated assembly, saved-state
verification, and Play Mode with a virtual keyboard. The two positive
runs and the blocked negative case are recorded in the M3 benchmark.

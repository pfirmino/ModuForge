# M8.2 independent reference interpretation fixtures

The original controlled 2D and perspective 3D reference illustrations
were prepared as independent input fixtures. The expected records
describe rendered pixel bounds and source colors, separate from the
OpenCode brief. They are never provided to Qwen-VL or loaded by the
interpretation route.

Acceptance for each positive run: correct 2D/3D dimension and projection;
recognize all four major landmarks including the supporting surface;
match each landmark to a distinct interpreted object, with image-bounds
intersection-over-union at least 0.50 and dominant RGB distance no more
than 75 (shaded 3D surfaces may appear darker); valid object/material and
part references and nonempty crop descriptions; original image identity
retained; no unsupported exact physical scale or world transform
asserted; no Unity mutations. For a flat 2D drawing that has no horizon
or perspective cues, the exact world camera angle is uncertain and
not scored. All runs use local Qwen models via the original OpenCode
entry point in the designated project. The invalid fixture must stop
before model inference or Unity mutation.

The benchmark measures interpretation, not scene reconstruction (M8.3
and M8.4). Pixel refinement may improve an initial model estimate only
where a unique RGB-connected region overlaps that estimate; ambiguous
regions retain their original model bounds.

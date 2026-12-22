# ModuForge Sprite Flash 2D

Apply a short color flash to a 2D sprite after a hit, pickup, or selection.

## Assembly

Add the component to a SpriteRenderer with a compatible shader that supports vertex color. Choose the flash color and duration, then connect an event to Flash. A repeated flash extends the effect and preserves the initial tint. The module temporarily owns SpriteRenderer.color.

Original ModuForge module. Draft for Unity 6.

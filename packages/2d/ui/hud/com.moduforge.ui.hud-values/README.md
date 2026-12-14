# ModuForge HUD Values

Bind a UI Toolkit progress bar and optional text counter in a 2D or 3D game's HUD.

## Assembly

Add this component to a UIDocument with Panel Settings and a UXML asset. Give the ProgressBar and Label unique names and set the same names in the Inspector. SetProgress accepts a normalized value, SetCount accepts an integer, and SetCounterText accepts a formatted string such as a timer or currency display. Either visual element may be omitted. Layout, styles, timer scheduling and gameplay state belong to the host project.

Original ModuForge module. Draft for Unity 6.

## Prototype run screens

Add PrototypeRunScreen to a UIDocument with Panel Settings and assign
the shared PrototypeRun. It builds a Play overlay, collectible HUD,
pause menu with Resume and Restart, and victory/failure results with
Restart. The same component works with the 2D and 3D recipes.

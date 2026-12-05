# Neon Rush — Free-drive city world

## Gameplay purpose
Replace the single forward race strip with a freely traversable, third-person low-poly city. The vehicle can travel north/south/east/west, turn, coast, brake, and reverse. There is no race timer, mandatory route, or checkpoint gate.

## World layout
The world is an endless deterministic 120 m road grid. A 24 m-wide street corridor runs along each grid line; intersections are open and connected. The active render window covers nearby blocks around the player and recentres as the player moves.

Districts are selected deterministically from grid coordinates:
- Downtown: central 5-by-5 block core with taller towers and lit windows.
- Residential: smaller buildings, occasional trees and parked cars.
- Industrial: low workshops and warehouses east of the centre.
- Park: green blocks with stylised low-poly trees west of the centre.

All city geometry is procedural OpenGL ES 2.0 triangle batches in the existing C++ renderer. No paid mesh-generation calls or external runtime libraries are required for the first city build.

## Navigation and collision
- Player movement is full 2D world movement, independent of the original track spline.
- Buildings have axis-aligned collision footprints with a small vehicle clearance margin.
- Collision response attempts axis sliding before stopping the vehicle.
- Roads, sidewalks, crosswalks, buildings and park blocks are generated from the same grid coordinates, so navigation and visual layout stay aligned.

## Mobile controls
Four simultaneous touch zones along the lower screen: steer left, steer right, brake/reverse, and accelerator. The chase camera follows vehicle heading. Speed is displayed without a race timer.

## POCO X4 Pro 5G performance target
- OpenGL ES 2.0; ARM64 NDK build.
- Low-poly box/pyramid geometry and vertex-colour materials.
- Render a bounded 5-by-5 block neighbourhood plus nearby road lines; regenerate as the player crosses grid cells.
- Keep all generated geometry in the existing per-frame batches; avoid external textures and high-poly assets in the first pass.

## Acceptance checks
1. Android ARM64 APK compiles and contains lib/arm64-v8a/libgame.so.
2. At launch, player car, road grid, buildings and camera are visible.
3. All four controls respond independently and can be used simultaneously.
4. Player can cross at least three intersections in each axis without hitting an artificial road-edge boundary.
5. Building collisions stop the car or allow sliding; player does not pass through building footprints.
6. No timer, score countdown, checkpoint gate, or automatic end-of-race screen interrupts exploration.
7. Runtime screenshots from the target phone are required before claiming visual/device validation.

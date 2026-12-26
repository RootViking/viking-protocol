# Viking Protocol

A third-person 3D arena brawler that runs in the browser. Fight waves of masked Wardens, choose a rune after each wave, break a boss every fifth wave and unlock new weapons.

Written in C++20 and compiled to WebAssembly, with a custom WebGL 2 renderer. Jolt runs the physics, ozz-animation the body motion and Effekseer the particle effects.

## Play

Open `dist/index.html` (Version 1) in a current version of Chrome, Edge, Firefox or Safari.

| Input | Action |
|---|---|
| WASD, mouse | Move, look |
| Left click | Light strikes, chain them |
| Right click or F | Heavy strike or launcher, dive slam in the air |
| Pistols | Hold right click to aim, T reloads, F fires a spinning volley |
| Space | Jump, twice for a double jump |
| Shift | Dash. Twice to roll or flip, with Space for an aerial. Hold to sprint. A late dash slows time |
| Dash or jump at a wall | Run along it, then strike to launch into a Warden, or jump off |
| 1 to 6, wheel | Weapons |
| Q, E, R | Slow time, shockwave, berserk |
| Esc | Pause |

On phones the game always plays in landscape, with touch controls. Gamepad support is included but untested on hardware.

## What is in Patch 1.2

- Four fighters with their own stats, signature weapon and ability
- One large mirrored arena with bases, towers, lifts, catwalks, bridges and lava, and a target range
- Wall-running, wall-climbing and a strike launched off the wall
- Weapons are found in the arena, wear out and reappear somewhere else
- Living arenas: breakable columns and walls, crumbling floors, stone slabs that rise between waves, swinging blades, fires that spill, and a crowd that reacts
- Ragdolls, crates and rubble simulated by Jolt
- A new hero sculpt with a simulated cloth coat, and re-sculpted Wardens
- Four original tracks that respond to health, the crowd and the last Warden standing, plus an optional YouTube radio

## Build

Install the [Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html), cmake and ninja, then:

```bash
export LIBS=$HOME/viking-libs
tools/setup_libs.sh
./build.sh
```

The hero asset `assets/hero.bin` is private and not included, so the build stops without it. `dist/` holds the Version 1 build. See `CHANGELOG.md`.

## Code

- `src/game.cpp`: player, enemies, waves, weapons, living arenas, camera
- `src/phys.h`: Jolt level collision, characters, ragdolls, props
- `src/rig.h`: ozz motion, pose blending, cloth and skinning
- `src/fxk.h`: Effekseer effects
- `src/level.h`: the arena
- `src/warden.h`, `src/sculpt.h`, `src/models.h`: enemies and weapons
- `src/anim.h`: poses and every strike in one table
- `src/render.h`, `src/shaders.h`: lighting, shadows, reflections, bloom
- `web/`: HUD, input, sound and music
- `tools/`: hero rigging, effect and material textures, `blender/` character and prop builds, `lightmap.sh` arena light baker (run it after changing `src/level.h`), library setup
- `LICENSES.md`: third-party work and its terms

## Rights

Copyright 2026. All rights reserved. The source is public to read; no license to reuse it is granted.

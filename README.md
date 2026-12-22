# Viking Protocol

A third-person 3D arena brawler that runs in the browser. Fight waves of masked Wardens, choose a rune after each wave, break a boss every fifth wave and unlock new weapons.

Written in C++20 and compiled to WebAssembly, with a custom WebGL 2 renderer. There is no game engine and there are no asset files: every model, animation, arena and sound is generated from code.

## Play

Open `dist/index.html` in a current version of Chrome, Edge, Firefox or Safari.

| Input | Action |
|---|---|
| WASD, mouse | Move, look |
| Left click | Light strikes, chain them |
| Right click or F | Heavy strike or launcher, dive slam in the air |
| Space | Jump, twice for a double jump |
| Shift | Dodge. A late dodge slows time |
| 1 to 6, wheel | Weapons |
| Q, E, R | Slow time, shockwave, berserk |
| Esc | Pause |

Touch controls appear on phones and tablets. Gamepad support is included but untested on hardware.

## What is in version 1

- Six weapons: fists, staff, twin axes, war hammer, storm gauntlets, rune bow
- Six enemy types, including the Archon boss
- Four arenas with launch pads, a healing spring and fire vents
- Ten runes, persistent weapon unlocks and best-run tracking
- Synthesised effects and an original adaptive score

## Build

Install the [Emscripten SDK](https://emscripten.org/docs/getting_started/downloads.html), then run `./build.sh`. Output goes to `dist/`.

## Code

- `src/game.cpp`: combat, enemy AI, waves, runes, bosses, arena features, camera, effects
- `src/anim.h`: skeleton, poses and every strike in one table
- `src/hero.h`: Viking, sculpted from distance fields
- `src/models.h`: Wardens, weapons, arenas
- `src/render.h`, `src/shaders.h`: shadows, reflections, bloom, cel shading
- `web/index.html`: HUD, menus and input
- `web/audio.js`: sound effects, score and the licensed-track player
- `LICENSES.md`: checklist for adding third-party music

## Rights

Copyright 2026. All rights reserved. The source is public to read; no license to reuse it is granted.

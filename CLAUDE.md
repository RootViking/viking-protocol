# Viking Protocol: guide for Claude

A third-person 3D arena brawler for the browser, on computers and phones. C++20 compiled to WebAssembly, custom WebGL 2 renderer. No Unity, Unreal, Godot or three.js.

The owner does not code. Explain results in plain words, act first, and be direct.

## Rules

- **Original game.** Moods such as "Path of Neo" and "Arkham Asylum" are references only. Never copy names, characters, costumes, logos or code from other games or films.
- **Private files.** `assets/hero.bin`, `assets/herobody.bin` and `assets/hero_*.jpg` hold the owner's likeness and are git-ignored. This repository is public: never commit them, a built `dist/` that contains them, or any `.glb`. Run `git restore dist` before committing. The committed `dist/` stays Version 1.
- **Licences.** Record every third-party file, sound or model in `LICENSES.md` before it ships. It must allow games, web distribution and commercial use. Do not copy AGPL or GPL code into the game.
- **Keep it hard to mash.** Standing still and clicking must lose. Moving, evading and switching targets must win.
- **Phones matter.** Check every visual change with touch emulation as well as on desktop.

## Build

```bash
export LIBS=$HOME/viking-libs
tools/setup_libs.sh        # once: fetches and compiles Jolt, ozz-animation and Effekseer
./build.sh                 # writes dist/
RAYS=60 tools/lightmap.sh  # after any visible change to src/level.h, about 6 minutes
```

- Publishing limit: 32 MiB per file. The build is split into `game.js`, `light.js`, `sky.js` and `tex.js` for that reason.
- Many source lines are long. A `//` comment in the middle of one silently disables the rest of the line. Use `/* */` there.
- The code map is in `README.md`.

## What the game is built on

| Tool | Used for | Licence |
|---|---|---|
| [JoltPhysics](https://github.com/jrouwe/JoltPhysics) | Collision, characters, ragdolls, crates and rubble (`src/phys.h`) | MIT |
| [ozz-animation](https://github.com/guillaumeblanc/ozz-animation) | Running, jumping, landing, hit reactions (`src/rig.h`) | MIT |
| [Effekseer](https://github.com/effekseer/Effekseer) | Lightning, healing and boss effects (`src/fxk.h`) | MIT |
| [Emscripten](https://github.com/emscripten-core/emscripten) | C++ to WebAssembly | MIT / NCSA |
| [CMU motion capture, BVH](https://github.com/una-dinosauria/cmu-mocap) | Punches, kicks and evades (`tools/mocap.py`, `src/mocap.h`) | Free for commercial use, credit in `LICENSES.md` |
| [Blender](https://www.blender.org) as a Python module (`bpy`) | Characters, props, weapons, mountains, texture baking (`tools/blender/`) | GPL tool, output is ours |
| [Playwright](https://github.com/microsoft/playwright) | Automated playtests and screenshots | Apache-2.0 |

## Skill packs

Three packs have been reviewed for this project. They are not installed in the repository. Install only what a task needs.

**[awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills)** (Apache-2.0, 82 skills)

```bash
npx skills add gamedev-skills/awesome-gamedev-agent-skills -y
```

**[blender-skills](https://github.com/arjun988/blender-skills)** (MIT, 95 skills), inside Claude Code:

```text
/plugin marketplace add arjun988/blender-skills
/plugin install blender-skills@arjun988
```

**[guizang-game-skill](https://github.com/op7418/guizang-game-skill)** (AGPL-3.0). **Ideas only. Never copy its code**: the licence could force this game to be open-sourced. Its best lesson: look at the picture, listen to the sound and press the keys at every step.

### Which skill for which job

| Job | From awesome-gamedev-agent-skills | From blender-skills |
|---|---|---|
| Hits, impact, hit-stop, shake | `game-feel` | `genre-action-combat` |
| Combat depth, bosses | `game-ai`, `ai-behavior-trees-utility-ai` | `genre-soulslike` |
| Runes, waves, replay value | `roguelike` | `genre-metroidvania-roguelike` |
| Camera | `camera-systems` | `camera-cinematography` |
| Arenas | `level-design`, `procedural-gen` | `environment-artist`, `set-dressing`, `scene-assembly`, `fantasy-worlds` |
| Lighting and mood | `game-visuals`, `shader-programming` | `lighting`, `lookdev`, `dark-gritty-mood` |
| Characters | `create-game-assets` | `character-artist`, `cloth-sim`, `sculpting`, `rigging`, `animation`, `hair-groom` |
| Weapons and props | `create-game-assets` | `hard-surface`, `prop-artist`, `materials`, `texture-workflow` |
| Speed and file size | `performance-optimization` | `asset-optimization`, `lod-pipeline`, `retopology` |
| Physics | `physics-tuning` | `physics-sim`, `collision-proxy` |
| Menus, HUD, controls | `game-ui-ux`, `input-systems` | |
| Sound and music | `audio-design` | |
| Saved progress | `save-systems` | |
| Testing | `web-game-playtest`, `game-loop` | `qa-review` |
| Selling and release | `itch-publish`, `steam-publish` | |

The engine-specific skills (Unity, Godot, Unreal, Roblox, Phaser, three.js) do not fit this code. Read them for ideas at most.

## All 15 reference repositories

| Repository | What it is | For this game |
|---|---|---|
| [gamedev-skills/awesome-gamedev-agent-skills](https://github.com/gamedev-skills/awesome-gamedev-agent-skills) | 82 game development skills | **Use** |
| [arjun988/blender-skills](https://github.com/arjun988/blender-skills) | 95 Blender skills | **Use** |
| [microsoft/playwright](https://github.com/microsoft/playwright) | Browser automation | **In use** for playtests |
| [op7418/guizang-game-skill](https://github.com/op7418/guizang-game-skill) | 3D browser action game workflow | **Ideas only**, AGPL-3.0 |
| [ahujasid/mcp-for-blender](https://github.com/ahujasid/mcp-for-blender) | Claude controls Blender on a computer | Optional, needs Blender installed. GPL-3.0 tool, do not ship its code |
| [ACE-Music/ACE-Step-1.5](https://github.com/ACE-Music/ACE-Step-1.5) | Music generator, MIT | Optional for the soundtrack, needs a graphics card |
| [scenario-labs/skills](https://github.com/scenario-labs/skills) | Image, video, audio and 3D generation, MIT | Optional, uses a paid service. Quote the cost first |
| [Donchitos/Claude-Code-Game-Studios](https://github.com/Donchitos/Claude-Code-Game-Studios) | 49 studio agents and 75 workflows, MIT | Optional. Heavy for one game, high token use |
| [ZSeven-W/dsh-game-studio](https://github.com/ZSeven-W/dsh-game-studio) | Games from templates, MIT | Skip here, possible for a new small game |
| [htdt/godogen](https://github.com/htdt/godogen) | Builds Godot games from a description, MIT | Skip here, possible for a new game |
| [hi-godot/godot-ai](https://github.com/hi-godot/godot-ai) | Godot toolkit, MIT | Skip, different engine |
| [CoplayDev/unity-mcp](https://github.com/CoplayDev/unity-mcp) | Claude controls Unity, MIT | Skip, different engine |
| [nexu-io/opengame](https://github.com/nexu-io/opengame) | Unity and Unreal agent, Apache-2.0 | Skip, different engine |
| [EpicGames/unreal-engine-skills-for-claude-code-plugin](https://github.com/EpicGames/unreal-engine-skills-for-claude-code-plugin) | Epic's Unreal skills, MIT | Skip, different engine |
| [rehan-remade/universal-modder](https://github.com/rehan-remade/universal-modder) | Mods existing PC games, MIT | Skip, not related |

Only the first two and `guizang-game-skill` have been read in detail. For the others, read the README and licence before relying on them.

## Fighters

`CAST` in `src/game.cpp` holds each fighter's numbers and `ability()` their signature move. Names and texts are `FT` in `web/index.html`. Models are built by `tools/blender/cast/<name>/<name>.py`, baked with `WHO=<name> python bake.py` there (then `tools/blender/unweb.py` for Brokk), and stored as `assets/<name>.bin` plus `web/tex/<name>_col.jpg` and `_nrm.jpg`. `build.sh` packs each into its own `f1.js` to `f3.js`, loaded only when picked.

## How to work on it

1. **Look before changing.** Take a picture of the current state and name what is weak.
2. **Prefer real data to hand-made poses.** Search the motion-capture index before animating by hand.
3. **Measure.** Compare speed, smoothness and how far a test player gets with the version before.
4. **Test in the page.** Drive the game with Playwright. `globalThis.VP.M` exposes test hooks: `_g_sim(steps, dt)` runs the game without drawing, `_g_btn`, `_g_move` and `_g_look` play it, `_g_bones` returns the skeleton, `_g_dbg` sets up a situation. All are at the end of `src/game.cpp`.
5. **Check before publishing.** Desktop, phone, both modes (Wardens and target range), all four fighters, every weapon and finishers. No script errors, in a sandboxed frame.
6. **Finish.** Update `CHANGELOG.md` and `LICENSES.md`, then commit.

# Third-party work in this game

| What | Source | License |
|---|---|---|
| Physics engine | [Jolt Physics](https://github.com/jrouwe/JoltPhysics), Jorrit Rouwe | MIT |
| Animation runtime | [ozz-animation](https://github.com/guillaumeblanc/ozz-animation), Guillaume Blanc | MIT |
| Fighting moves in `assets/mocap.bin` | [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu), BVH conversion by Bruce Hahne | Free for research and commercial use. The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217 |
| Movement clips in `assets/anim` | [Universal Animation Library](https://quaternius.com/packs/universalanimationlibrary.html), Quaternius, as shipped with ozz-animation | CC0 |
| Effect runtime | [Effekseer](https://github.com/effekseer/Effekseer), Effekseer Project | MIT |
| Effects in `assets/fx` | Effekseer samples by NextSoft, Pierre and AndrewFM. Textures repainted for this game by `tools/fx_textures.py` | CC0 |
| Material textures in `web/tex` | Generated from scratch by `tools/textures.py`, no source images | Original work |
| Characters, statues, prows and longship in `assets/*.bin` | Modelled for this game with [Blender](https://www.blender.org) by the scripts in `tools/blender` | Original work |
| Hero body sculpt and portrait | Supplied by the project owner. Head measured from the portrait with [MediaPipe](https://github.com/google-ai-edge/mediapipe) (Apache 2.0, build tool only) | Owner's own, not in this repository |

MIT requires keeping the copyright notices of Jolt, ozz-animation and Effekseer with the game. This file does that:

- Jolt Physics: Copyright 2021 Jorrit Rouwe
- ozz-animation: Copyright Guillaume Blanc
- Effekseer: Copyright (c) 2011 Effekseer Project

## Music

The game's own music in `web/audio.js` is original. The YouTube radio plays through YouTube's own visible player. No YouTube audio is copied, stored or distributed. Playlists are chosen by their owners and can change, so check YouTube's terms before relying on the radio in a paid release.

Before adding a third-party track, record it here and confirm the license covers games, web distribution, commercial use, and a released game after any subscription ends.

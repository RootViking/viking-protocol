# Changelog

## Unreleased

- Choose a fighter before each run: Viking, Ylva the huntress, Brokk the smith and Runa the seer. Each has their own health, speed, damage, strength, weakness, signature weapon (which lasts far longer) and ability: shockwave, raven storm, forge ring, rune ward. Their models load only when picked
- Training: every rank gives a point to spend on nine lasting choices, free to change at any time
- Trials: each wave after the first sets a small goal that heals and pays renown
- Viking: a stitched mark on his coat that gains strands with rank and burns with Momentum and rage, eyes and head that follow the nearest threat, breathing that deepens when hurt
- Wardens: leg shots cripple, shoulder shots turn them, quick ones slip out of your sights, and those who see a finisher fall back
- Weather and place: wind that drives coats, snow, chains and sound together, distant lightning and thunder, ravens that scatter at gunfire, embers over the lava, fire, lava and chain sounds by distance
- Physics: bullets and blasts move fallen bodies, hanging weights swing, pistols throw out brass
- Burning ground uses real flames, and sparks are fine hot lines instead of bars
- Fixed an endless loop of falling into the lava: a fall now always returns you to firm ground away from any edge
- Standing still is now truly still: feet planted, only breathing, with every weapon
- Two speed settings, one for looking around and one for aiming, both remembered
- Pistol arms rise, follow the aim and settle smoothly instead of snapping
- One arena, the Broken Citadel, more than twice the size of the old ones and mirrored in both directions: two bases under rune gates, flank lanes with catwalks, four towers with lifts, ruins, bridges over fire and the great tree at the centre. The four earlier arenas are gone
- Things to shoot: casks that burst in chains, weights hung on chains, bells that stun, crates and masonry
- Gunplay: hold to aim over the shoulder, magazines and reloading, recoil and spread, exact hits on body and head, damage that falls with distance. Shots go to the first thing under the cursor. Bullets can no longer be blocked by a flat-footed rule meant for fists
- Target range: thirty shields a round with accuracy, gold hits and time
- Counters removed
- Fixed the hero throwing a punch while standing still: the captured stance had contained one
- Shadows now cover the whole arena
- Free-flowing fights: strikes carry you to the Warden you push towards, with a flying kick across a gap. Moving from one Warden to the next builds Momentum
- Evades: Shift dashes, a second Shift rolls or flips by direction, Shift with Space is an aerial, Shift in the air is a twist, and standing still before a shot leans under it. The distance travelled is the performer's own
- A heavier hero: slower to start, turn and stop, with a skid out of a sprint, leaning into turns and landings that sink
- Moves blend by carrying the body's own speed, which removes about nine tenths of the sudden jerks
- Wardens hit a little harder and attack in slightly larger groups. Fixed the finisher marker stretching across the arena
- Punches, kicks and stances are motion-captured from real fighters. Weapon moves carry captured hips, legs and torso. Several moves alternate between two versions
- An aiming cursor in the middle of the screen. It frames the Warden you will strike, turns red over the head, widens with recoil and marks hits and kills. Pistols, bow and thrown axes go exactly where it points, and head shots do more damage
- Bodies keep the speed of their limbs when knocked down, brace for a moment before going limp, and bowl over other Wardens they are thrown into
- Wardens again circle behind a player who stands still and steer around walls. A misplaced comment had switched this off
- Every arena is captured from inside, and metal, leather, wet stone and glass reflect it, on phones as well
- Night sky: a snow-covered range rendered in Blender, moonlit clouds, a moon and stars. Each arena has its own light, fog and colour grade
- Set dressing sculpted in Blender: carved wall friezes, fallen columns, rock heaps, abandoned swords and helms, candles and ivy, all with re-baked light
- Hits throw a flash, splinters, embers and dust; dust and smoke are torn by noise. Fighters are edged by the key light
- Fixed stray bright pixels along small triangles
- Momentum: moving, dashing and wall-running make strikes stronger and break guards. Standing still makes them weak and easy to block
- Wardens finish attacks they have started, recover from repeated hits, and surround a player who stays put
- Dashing just as a strike lands opens nearby guards. Strikes from behind do extra damage
- Wardens hit harder and healing between waves is lower
- The inside of the coat no longer catches light
- New weapons: twin pistols that fire while running, jumping and wall-running, and a katana with a dash-through cut
- Weapon tiers: Common on the ground, Rare on raised spots, Relic on hanging shelves reached by launch pad or wall-run, with a Warden sent to guard them
- Graphics: original stone, flagstone, oak and metal textures, worn block edges, staggered masonry, carved pillars, statues, banners, shields, rubble and iron braziers
- Graphics: contact shadows, light shafts, and a ruined citadel on the horizon in all four arenas
- Wardens and the hero's coat, boots and hands rebuilt in Blender with cloth-simulated folds and baked surface detail. All six Warden kinds share one look, with their own colours, horns, armour and weapons
- Traced lighting baked into every arena: soft sky light, torchlight and light bouncing between surfaces
- Wall torches, Warden statues and dragon prows everywhere, and a centrepiece for each arena: a hanging longship, a floating rune gate, a carved world tree and a chained forge hammer. Their runes light the ground
- All seven weapons remodelled, and fires burn with animated flames
- Weapon swings leave a fine arc of light
- Faster: arena parts out of view are skipped, and shadows and reflections use light copies of the props
- Wardens standing against the camera fade so they never block the view
- Finishers: a heavy strike ends a staggered Warden marked in orange, restores health and fills Momentum
- Signature moves: Stalkers pounce, Bulwarks charge and stun themselves against walls, Shades blink behind you. Waiting Wardens spread out to surround you
- Ranks: renown from every run is kept and unlocks lasting boons
- Hits freeze only the two fighters involved, bodies rock when struck, and limbs follow through on springs
- Phones have their own rendering path: stone textures and full characters always on, higher resolution, sharpening and a brighter picture
- Touch controls scale to the space a phone really has, and no longer sit under pause and mute
- Weapon markers no longer print over each other
- Pause and mute can be tapped during a fight on phones
- Automatic quality climbs back after a slow spell, on every device
- The world tree's roots are solid and can be walked on

## Patch 1.2

- New hero: face sculpted from the owner's portrait, long black coat with lapels, black shirt and gold pin
- Removed white flashes: no blink on hits, limited highlights, and weapon trails that no longer flare when seen edge-on
- Hits show as orange sparks
- Larger multi-storey arenas with breakable columns, crumbling floors, rising slabs, swinging blades and a crowd
- Wall-running, wall jumps and a strike launched off the wall
- Weapons are found in the arena and wear out
- Re-sculpted Wardens, ragdolls and physics debris
- Four adaptive music tracks and an optional YouTube radio
- Phones always play in landscape

The hero asset (`assets/hero.bin`) is private and not in this repository, so the build needs that file added first. `dist/` still holds the Version 1 build.

## Version 1

- First release: six weapons, six enemy types, four arenas, runes and bosses

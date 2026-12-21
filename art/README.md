# Razor Crest art

Use the [project build instructions](../README.md) to assemble the ship. The 24 files in [game](game/) use paths relative to the game resource root. Preserve their names, case and directory structure when packing them. The project builder also generates the cockpit camera, object templates, names, tables and registrations.

## What the ship loads

| Resource | Purpose |
| --- | --- |
| `appearance/razor_crest.pob` | Exterior, one walkable cell named `bridge`, the viewing portal and cabin lights |
| `appearance/collision/razor_crest_bridge.flr` | Walking floor and boundaries, including clearance around the pilot chair |
| `appearance/of_razor_crest_r0.apt` and `appearance/lod/of_razor_crest_r0.lod` | Exterior model selection and shared hardpoints |
| `appearance/mesh/of_razor_crest_r0_l0.msh` and `of_razor_crest_r0_l1.msh` | Near and distant exterior meshes with matching cockpit frames and paired exhausts |
| `appearance/mesh/of_razor_crest_r1.msh` | Cabin, controls and an invisible surface that stops the on-foot orbit camera at the canopy |
| `shader/of_razor_crest/` and `texture/of_razor_crest/` | Eleven ship material definitions and five DXT1 textures with mipmaps. The hull and cabin use 1024-pixel atlases. |
| `clientdata/ship/client_shared_player_razor_crest.cdf` | Twin engine and booster glows, damage stages, contrails and sound references |

Use the same portal and floor files for the client and server. The stored portal layout CRC is `0xbc411193`. Lighting updates retained that value. The pilot chair is an interactive object placed by the interior layout, so keep the seat area clear when editing the cabin.

## Source and dependencies

The exterior came from the project's near and distant Meshy exports. The bridge uses the Old Flurry cabin model. The ship materials bind the project's own textures and indicator colors to the game's existing effects. The client data file specifies where the effects attach. Keep `engine_glow1`, `engine_glow2`, `exhaust1`, `exhaust2` and `engine_sound1` consistent across both hull meshes and the exterior LOD.

[resources.json](resources.json) records each shipped file's byte count, SHA-256 and resource references. The separate `requiredGameFiles` section lists 26 direct and 46 indirect dependencies supplied by a compatible game installation. Those resources include the invisible collision shader, effect programs, particles and audio. The list covers this art tree only. The builder also needs the local `cockpit/yt2400.iff` to generate `cockpit/razor_crest.iff`.

After installing, check that the pilot can see through the canopy, release the controls, walk around the chair and sit down again. Orbit the camera beside each window and try selecting the controls from inside. The canopy collision surface can also intercept clicks aimed at objects outside. Test both engine trails while accelerating and boosting.

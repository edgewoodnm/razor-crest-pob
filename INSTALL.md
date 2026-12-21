# Porting the ship and deed

Work on a test branch with a disposable database copy and a clean test client. Back up the effective server files, startup overrides, client package, executables and database before changing a running installation. Use the same game revision for both sides.

## 1. Prepare the data

From the repository root run `python build.py --list-inputs`. Make a workspace outside the checkout, for example `../crest-inputs`. Copy each listed file from your own installation, retaining its path after the first directory. Use effective files after overlays have been resolved. The builder consumes loose compiled files.

| Input directory | Source | Contents |
| --- | --- | --- |
| `server/` | Usually `data/sku.0/sys.server/compiled/game/` | YT-2400 ship, device and deed, interior and five server tables |
| `shared/` | Usually `data/sku.0/sys.shared/compiled/game/` | Shared templates, chassis and attachment tables, object registry |
| `client/` | Highest-priority client files extracted from your installation | Client versions of the shared inputs, cockpit and three English string tables |

For example, place the server ship at `../crest-inputs/server/object/ship/player/player_yt2400.iff`. The client cockpit belongs at `../crest-inputs/client/cockpit/yt2400.iff`. Check [art/resources.json](art/resources.json) for the separate effects, sounds and other resources the client must already supply.

```sh
python build.py --inputs ../crest-inputs --out ../crest-output
```

Use a new output directory for each build. The builder checks the bundled art, merges the existing tables and strings, adds six names to each registry and creates the new templates, cockpit and layout. It keeps the original YT-2400. An existing row, an incompatible schema or an ID collision requires review. Never remove another server’s content to make the checks pass.

To exercise the integration test as well, set the environment variable `CREST_INPUTS` to your input root and run `python -m unittest -v`. Without it, the local input test is skipped. The test builds in temporary storage.

## 2. Review the output

- `manifest.json` records the old and new SHA-256 for each path. A null old hash indicates a new path. Check for collisions outside the input subset. Rebuild if the original files have changed since extraction.
- `server/` contains three templates, a new two-station interior, and five extended tables for type, movement, arrival, flight computer and bridge height.
- `shared/` contains three shared templates, the chassis and attachment tables, registry, portal layout and floor. Keep the server and client portal and floor bytes identical. The client shared ship also binds the visual effects file.
- `client/` contains the full ship overlay. Pack its **contents** at the game resource root with your own build tools. Keep the registry, three English string tables and chassis table above older copies. Check the effective files in an ordinary installation without developer overrides.

If multiple override layers supply the same registry or table, preserve each layer’s existing content. Run separate builds using that layer’s original input, then take only its corresponding merged output. Make the changes part of your persistent build or restore process. Never overwrite a locally extended table with a file from another server.

## 3. Integrate the code

1. Follow the [Java instructions](java/README.md). Merge four existing scripts, add the new deed class and compile all five. The deed template calls `old_flurry.razor_crest_deed`. Keep this package path unless you change the template builder too.
2. Follow the [native instructions](native/README.md) for the server seat and client launch UI. The bridge patch is optional and applies only to the documented owner permission issue. Review each diff before rebuilding.
3. Confirm the ship’s public template path is `object/ship/player/player_razor_crest.iff` and its type is `player_razor_crest`. The helper that redeems the deed takes the shorter name `razor_crest`. Preserve the owner arrival at `(0, 0, -4.9)` in the `bridge` cell.

## 4. Register and deploy on a test server

Check [the registration script](database/register.sql) against your schema. The script uses signed IDs in Oracle. The IFF registries use the same identifiers as unsigned values. If your build already manages database registrations, use its normal import process for the six pairs. Otherwise run the script once from a new SQL*Plus session connected to the game schema during the saved maintenance stop. It commits its changes. Existing exact pairs are accepted and a conflicting name or ID aborts the transaction. Use [verify.sql](database/verify.sql) to check the results.

With players offline and a confirmed save, install the generated server and shared directories at their matching roots, plus the rebuilt server and scripts. Install the matching client build and archive for testers. Restart and inspect the logs for missing templates, invalid class references, attachment warnings and portal mismatches. Check the six template entries before granting a deed.

## 5. First flight

On an isolated test character with a free inventory and datapad slot, use your server’s GM tool to create one deed. On branches supporting this command, replace the placeholder with the inventory container ID of that test character.

```text
/object createIn object/tangible/ship/crafted/chassis/razor_crest_deed.iff <inventory-container-id>
```

1. Try an uncertified character and a full datapad. Confirm the deed survives a failed claim. Redeem once with an eligible pilot. Confirm one ship control device appears and the deed is consumed. Check a repeated action cannot duplicate the ship.
2. Fit compatible components at the starship terminal, including a reactor, engine, weapon capacitor, pilot guns and a booster for the effects check. Test the mass limit. The bare deed supplies the chassis.
3. Launch while grouped. Confirm only the pilot travels. Switch from another ship with pending invitations and repeat direct launch and starport travel. Check a normal passenger ship still accepts guests.
4. Stop in safe space. Use **Leave Ship Station**, walk the ramp, use the terminal and retake the chair. Repeat with `/unpilotShip`. Check the interior lights, canopy, camera, controls and landing spot.
5. Check both engine glows, booster effects and pilot weapons against an ordinary hostile target. Repeat after leaving and retaking the chair. Home port, store, reconnect and relaunch. Verify the ship and fittings persist.

## Recovery

Stop new grants if an issue appears. Before removing templates or registrations, run the reference check in [verify.sql](database/verify.sql) and check any other persistence stores your fork uses. Existing deeds, devices or ships need their definitions. Keep compatible data available until those objects have been safely migrated. On a clean disposable instance, restore the matching database snapshot, files, overrides, client and executables together. Recheck an original passenger ship after rollback.

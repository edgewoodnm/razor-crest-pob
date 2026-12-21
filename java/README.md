# Solo ship scripts

The Razor Crest has a walkable interior and one pilot. Group membership is allowed. A request carrying a guest is refused before launch or starport travel. The server enforces this rule even when a client still offers invitations.

## Merge and build

Use a clean working copy of your server’s Java game source. Start in the directory containing `script/`, typically `dsrc/sku.0/sys.server/compiled/game`. Set `CREST` to the absolute path of this repository. The example uses a POSIX shell and Git.

~~~sh
git apply --check --ignore-space-change "$CREST/java/razor-crest.patch"
git apply --ignore-space-change "$CREST/java/razor-crest.patch"
mkdir -p script/old_flurry
cp -n "$CREST/java/script/old_flurry/razor_crest_deed.java" script/old_flurry/
~~~

If a hunk does not match, use the method names below to merge that change manually. Keep any local travel, tutorial, ownership and certification checks. If the deed file already exists, compare it with [the supplied source](script/old_flurry/razor_crest_deed.java) before compiling.

Run your normal server script build against the matching game libraries. For a standalone compile check, set `SCRIPT_CP` to your server’s compiled Java classes and dependency JARs. The example uses Java 11 and a disposable output directory.

~~~sh
out=$(mktemp -d)
javac --release 11 -proc:none -encoding UTF-8 -cp "$SCRIPT_CP" -d "$out" \
  script/old_flurry/razor_crest_deed.java \
  script/library/space_utils.java script/library/space_transition.java \
  script/space/terminal/terminal_space.java script/space/combat/combat_ship_player.java
~~~

Ship the five scripts together with your templates, ship tables, registrations and [native changes](../native/). Use your server’s build output and normal deployment process. Check for startup overrides that replace these classes.

## Integration points

| Class | Required behavior |
| --- | --- |
| `space_utils` | Add `razor_crest` to the existing type list in `isPobType(String)`. Keep every other entry. |
| `space_transition` | Keep the original start lookup as `resolveStartLocations`. Hide passenger starts from public callers and use the owner lookup in `handlePotentialSceneChange`. Check the roster at the start of `launch`. |
| `terminal_space` | In `OnAboutToLaunchIntoSpace`, check the roster immediately after resolving the ship from the control device. This also covers starport travel. |
| `combat_ship_player` | Route `cmdLeaveStation` for the exact ship and pilot chair. Check local authority, the pilot and both parent links. Call native `unpilotShip` once. A repeated exit on the deck does nothing. |
| `old_flurry.razor_crest_deed` | Attach to `object/tangible/ship/crafted/chassis/razor_crest_deed.iff`. The template is a finished deed. |

The ship must resolve to `object/ship/player/player_razor_crest.iff`. Keep the `bridge` cell, `object/tangible/shipcontrol/shipcontrol_falcon.iff` chair and the owner arrival row at local `(0, 0, -4.9)` in `datatables/ship/ship_start_locations.iff`. Removing this row breaks recovery into an unpacked ship. Apply the roster guard to any extra passenger travel routes on your fork.

## Deed and testing

The reference `space_crafting.createChassisFromDeed` checks certification, creates the datapad control device and ship, sets ownership and consumes the deed. It takes the bare type `razor_crest`, 10,000 maximum and current hull HP and 5,255,250 component mass. The template requires the YT-2400 certification. The helper removes components, so fit the ship before launch.

The helper can return null on success. Never retry based on that value. If a new control device appears while the deed survives, the script sets `old_flurry.crest.reviewDevice` and blocks reuse. Inspect both objects before resolving that case.

Test an uncertified player, a full datapad and a successful single redemption. Then try solo launch, guest refusal, leaving and reusing the chair, relogging aboard and landing. Confirm a stock passenger ship can still carry guests. These checks require the matching game client and server.

# Native integration for the Razor Crest

Use these source patches with your own compatible SWG Source server and client trees. They ship separately because the server controls pilot transfers and boarding, while the client displays the launch options.

| Component | Build target | When to use it |
| --- | --- | --- |
| [seat.patch](seat.patch) | Game server | Pilot exit from the stock Falcon chair in the Crest's bridge. Preserves pilot control after a rejected transfer if the same pilot is still seated. |
| [bridge.patch](bridge.patch) | Game server, optional | A public bridge refuses its active owner in God Mode with an empty ban list. Check the conditions below before including this change. |
| [client.patch](client.patch) | Game client | Disable Group for the Crest, close a stale invitation panel and clear passenger approvals for both Launch and personal starport travel. |

The server's solo boarding scripts are still required. The client patch only changes the launch interface. Older clients and other launch paths can still submit passengers.

## Check and stage

Use Python 3.9 or newer. The [helper](port.py) needs only the standard library. Run it from the package root. Pass the directory containing `src/` for each checkout.

```sh
python3 native/port.py seat /path/to/server
python3 native/port.py client /path/to/client
python3 native/port.py bridge /path/to/server
```

By default these commands check the source and verify a reversible in-memory edit. Skip the optional bridge step if your branch already handles empty ban lists correctly. To write review copies, choose fresh directories outside the input trees. Their parents must already exist.

```sh
python3 native/port.py seat /path/to/server --out crest-seat
python3 native/port.py client /path/to/client --out crest-client
python3 native/port.py bridge /path/to/server --out crest-bridge
```

Each output directory contains only the affected source files at their original relative paths. Input files stay untouched. The helper keeps LF or CRLF and refuses mixed line endings, ambiguous matches, unexpected launch routes and existing output directories. A mismatch calls for a manual port. Review the changes, then merge the selected files into a working copy of the same revision. Keep those generated files local to your source tree.

Build the changed `serverGame` objects and relink your game server using its existing build process. Rebuild `swgClientUserInterface` and relink your client with your usual configuration. The patches do not require an extra compile flag. Rebuild on a test branch first. Keep the original binaries and matching scripts together for rollback.

## Compatibility and manual port

**Seat.** In `serverGame/src/shared/object/CreatureObject_Ships.cpp`, locate `CreatureObject::unpilotShip()`. The patch expects the native slotted pilot lookup followed by a cell or world transfer and client control cleanup.

- Match the server templates `object/ship/player/player_razor_crest.iff` and `object/tangible/shipcontrol/shipcontrol_falcon.iff` together. Other hulls using that chair retain their existing behavior.
- Prefer the native attachment. Only when it is absent, consider the chair's direct parent cell. Require authoritative objects, a common non-null portal, matching ship and pilot, and cell 1 named `bridge`. The shipped seat uses local position `(0, 0.8, 3.913)`, up `+Y` and forward `+Z`. If you moved or rotated it, review the transform checks against your own layout.
- Reject a missing or conflicting destination for this station. Keep the native cell transfer, its one-metre step back and all permission checks. If transfer fails while the same pilot still controls that chair and ship, return failure before removing control. The patch never grants control or teleports a pilot.

**Optional owner permission fix.** In some branches, `CellPermissions::isOnList` returns true for an active God Mode player before examining any entries. The public branch of `CellObject::isAllowed` negates that test for bans. This can produce container error 30 on an empty list. The helper checks for this implementation in the adjacent `CellPermissions.cpp`. If your branch differs, inspect its permission logic before proceeding.

The added check applies only to a public, empty-ban-list bridge with the exact Crest template, direct ship ownership by the active player character, and matching cell and portal identifiers. It uses the stored owner ID. The check affects all access queries for this bridge, including the existing master-delegation path. It leaves private cells, nonempty ban lists, login, command permissions and all account settings alone. This is unnecessary for servers without the affected behavior.

**Client.** In `swgClientUserInterface/src/shared/page`, integrate both changes. `SwgCuiShipView.cpp` checks `object/ship/player/shared_player_razor_crest.iff`. `SwgCuiTicketPurchase.cpp` checks the resolved control device `object/intangible/ship/shared_razor_crest_pcd.iff`. The latter keeps the branch's normal behavior if the device cannot be resolved. Leave `isPobShip()` and `isMultiPassenger()` unchanged so interior traversal and alternate ship-view entry points still work. If your client has additional launch actions, examine each one for a shared accepted-members list.

## Test and roll back

1. As a regular pilot, launch, stand up with both the button and `/unpilotShip`, walk aft, return and pilot again. Confirm the chair releases onto the deck. Land, store and relaunch.
2. In a controlled test, reject a cell transfer. Confirm there is no world ejection or loss of control while the same pilot remains seated. Check that another ship using the same chair behaves as before.
3. If using the owner patch, test the affected owner with God Mode active and inactive. Check private and banned access, a non-owner, and a stock public ship. All existing denials should remain effective except the identified empty-list owner case.
4. Accept a passenger in a stock multiplayer ship, then switch to the Crest. Check Group is disabled and direct launch and personal starport travel take only the pilot. Repeat on any atmospheric launch path. Confirm a stock ship still takes passengers and an older client cannot bypass the server's solo rule.

For a source rollback, use `--reverse` with the selected component and the patched checkout, for example `python3 native/port.py seat /path/to/patched-server --reverse --out crest-seat-undo`. Review the output and rebuild. Reconcile intervening edits if the context no longer matches.

Local checks exercised both line-ending styles, reversed the edits byte for byte and tested both stock and atmospheric client layouts. Extracted C++ methods passed 37 seat cases and 49 permission cases with stand-in objects. The UI changes matched the tested two-file client change. Your branch still needs a full build and in-game checks.

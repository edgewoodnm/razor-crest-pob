"""Build a Razor Crest overlay from an operator's own compiled SWG Source data."""
import argparse
import hashlib
import json
from pathlib import Path
from struct import pack
import sys

from formats import Table, registry, replace, require, strings, template, zstring

ROOT = Path(__file__).resolve().parent
CREST = "player_razor_crest"
YT = "player_yt2400"
HULL = "appearance/of_razor_crest_r0.apt"
PORTAL = "appearance/razor_crest.pob"
FLOOR = "appearance/collision/razor_crest_bridge.flr"
COCKPIT = "cockpit/razor_crest.iff"
EFFECTS = "clientdata/ship/client_shared_player_razor_crest.cdf"
REGISTRY = "misc/object_template_crc_string_table.iff"
CHASSIS = "datatables/space/ship_chassis.iff"
MOUNTS = "datatables/space/ship_chassis_player_razor_crest.iff"
INTERIOR = "datatables/ship_interiors/player_razor_crest.iff"
ITEMS = [
    ("object/ship/player/player_razor_crest.iff", -533088209, -852319160,
     "space_ship", CREST, "Razor Crest",
     "A walkable ship with two pilot-controlled cannons. Requires the YT-2400 certification."),
    ("object/intangible/ship/razor_crest_pcd.iff", 1327015783, -1987024780,
     "space_item_n", "razor_crest_pcd", "Razor Crest",
     "Manage the Razor Crest at a starship terminal."),
    ("object/tangible/ship/crafted/chassis/razor_crest_deed.iff", -1283150440, 741200070,
     "space/space_item", "razor_crest_deed", "Razor Crest Deed",
     "Use to claim your Razor Crest. Requires the YT-2400 certification to pilot."),
]
SHIP, PCD, DEED = [item[0] for item in ITEMS]
TABLES = {
    "ship/shiptype": ({"name": YT}, dict(name=CREST, HitPoints=10000, massMax=5255250)),
    "ship/chassis_modifiers": ({"strChassis": YT}, dict(strChassis=CREST, fltMaxSpeedModifier=0.82)),
    "ship/ship_start_locations": ({"template": SHIP.replace("razor_crest", "yt2400")},
                                  dict(template=SHIP, slot="", cell="bridge", x=0, y=0, z=-4.9)),
    "space_combat/ship_droid_assignments": ({"droidSpecies": YT + ".iff"}, {"droidSpecies": CREST + ".iff"}),
    "structure/cell_height": ({"template": SHIP.replace("razor_crest", "yt2400"), "cell": "bridge"},
                              dict(template=SHIP, max_height=3.15, min_height=-0.2)),
}


def shared(path):
    folder, name = path.rsplit("/", 1)
    return folder + "/shared_" + name


def donor(path):
    return path.replace("razor_crest", "yt2400")


def registrations():
    return [(key, name) for path, server_id, shared_id, *_ in ITEMS
            for key, name in ((server_id, path), (shared_id, shared(path)))]


def inputs():
    common = [REGISTRY, CHASSIS, donor(MOUNTS)] + [donor(shared(path)) for path, *_ in ITEMS]
    return {
        "server": [donor(path) for path, *_ in ITEMS] + [donor(INTERIOR)]
                  + ["datatables/" + key + ".iff" for key in TABLES],
        "shared": common,
        "client": common + [donor(COCKPIT)] + [f"string/en/{item[3]}.stf" for item in ITEMS],
    }


def encoded(value):
    return b"\x01" + zstring(value)


def server_template(data, path):
    edits = {"sharedTemplate": encoded(shared(path))}
    if path == SHIP:
        edits["shipType"] = encoded(CREST)
        require(b"space.ship.ship_interior\0" in data, "YT-2400 interior script missing")
    if path == DEED:
        old, new = encoded("space.crafting.yt2400_deed"), encoded("old_flurry.razor_crest_deed")
        from formats import transform
        matches = []

        def scripts(tag, body):
            if tag == b"XXXX" and body.startswith(b"scripts\0"):
                matches.append(body[len(b"scripts\0"):])
            return body

        transform(data, scripts)
        require(len(matches) == 1 and matches[0].count(old) == 1, "unexpected donor deed scripts")
        edits["scripts"] = matches[0].replace(old, new)
    return template(data, edits)


def shared_template(data, item, client):
    path, _, _, table, key, *_ = item
    label = b"\x01" + encoded(table) + encoded(key)
    fields = dict(objectName=label, detailedDescription=b"\x01" + encoded(table) + encoded(key + "_d"))
    if path in (SHIP, PCD):
        fields.update(appearanceFilename=encoded(HULL), clientDataFile=encoded(""))
    if path == SHIP:
        require(b"cert_starships_yt2400\0" in data, "check YT-2400 certification")
        fields.update(lookAtText=label, cockpitFilename=encoded(COCKPIT), portalLayoutFilename=encoded(PORTAL))
        if client:
            fields["clientDataFile"] = encoded(EFFECTS)
    return template(data, fields)


def extend(data, selector, changes):
    tab = Table(data)
    key = next(iter(selector))
    require(all(r[key] != changes[key] for r in tab.rows), f"existing row {changes[key]}")
    row = tab.select(**selector)
    if key == "droidSpecies":
        require(row["usesDroidOrFlightComputer"] == "flight_computer", "unexpected flight computer")
    if key == "name" and "weapon_0_hitweight" in tab.names:
        require(row["weapon_0"] == row["weapon_1"] == "wpn_0", "unexpected YT-2400 weapons")
    row.update(changes)
    return tab.emit([row])


def cabin(data):
    tab = Table(data)
    layout = [
        ("object/tangible/shipcontrol/shipcontrol_falcon.iff", 0, 0.8, 3.913),
        ("object/tangible/terminal/terminal_pob_ship.iff", 1.5, 0.65, -5.65),
    ]
    rows = []
    for path, x, y, z in layout:
        row = tab.select(strTemplate=path, strCellName="bridge")
        require([row["flt" + a] for a in ("JX", "JY", "JZ", "KX", "KY", "KZ")] == [0, 1, 0, 0, 0, 1]
                and row["intNoCreate"] == 0, f"check station orientation and creation flag for {path}")
        row.update(fltPX=x, fltPY=y, fltPZ=z)
        rows.append(row)
    return tab.emit(rows, append=False)


def attachments(data):
    tab = Table(data)
    require(tab.names == ["component", "engine", "booster", "weapon_0", "weapon_1"] and tab.rows,
            "unexpected YT-2400 attachment table")
    clean = [dict(component=r["component"], engine="", booster="", weapon_0="", weapon_1="") for r in tab.rows]
    return tab.emit(clean, append=False)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def art():
    records = json.loads((ROOT / "art/resources.json").read_text(encoding="utf-8"))["shipFiles"]
    require(len(records) == 24, "incomplete ship art list")
    files = {}
    base = (ROOT / "art/game").resolve()
    for name, info in records.items():
        path = (base / name).resolve()
        require(base in path.parents and path.relative_to(base).as_posix() == name, f"invalid art path {name}")
        raw = path.read_bytes()
        require(digest(raw) == info["sha256"], f"art mismatch {name}")
        files[name] = raw
    return files


def derive(source):
    server, common, client = (source[key] for key in ("server", "shared", "client"))
    game = art()
    shared_out = {name: game[name] for name in (PORTAL, FLOOR)}
    server_out = {INTERIOR: cabin(server[donor(INTERIOR)])}
    for table, (selector, changes) in TABLES.items():
        path = "datatables/" + table + ".iff"
        server_out[path] = extend(server[path], selector, changes)
    for item in ITEMS:
        path, _, _, table, key, name, description = item
        server_out[path] = server_template(server[donor(path)], path)
        stf = f"string/en/{table}.stf"
        game[stf] = strings(client[stf], {key: name, key + "_d": description})
    game[COCKPIT] = replace(client[donor(COCKPIT)], {
        b"1OFF": pack("<3f", 0, -0.17, 0), b"HYPR": pack("<3f", 0, 2.22, 3.92)})
    for stock, target in ((common, shared_out), (client, game)):
        for item in ITEMS:
            path = shared(item[0])
            target[path] = shared_template(stock[donor(path)], item, target is game)
        target[CHASSIS] = extend(stock[CHASSIS], {"name": YT}, {"name": CREST})
        target[MOUNTS] = attachments(stock[donor(MOUNTS)])
        target[REGISTRY] = registry(stock[REGISTRY], registrations(), repack=target is game)
    for path in (CHASSIS, MOUNTS):
        require(Table(shared_out[path]).rows[-1] == Table(game[path]).rows[-1], f"client/server mismatch {path}")
    require(shared_out[MOUNTS] == game[MOUNTS], "client/server attachment lists differ")
    return {"server": server_out, "shared": shared_out, "client": game}


def build(base, destination):
    base, destination = base.resolve(), destination.resolve()
    require(not destination.exists() and not destination.is_relative_to(base),
            "choose a new output directory outside the input tree")
    required = inputs()
    missing = [f"{layer}/{path}" for layer, names in required.items() for path in names
               if not (base / layer / path).is_file()]
    require(not missing, "missing inputs\n  " + "\n  ".join(missing))
    source = {layer: {name: (base / layer / name).read_bytes() for name in names}
              for layer, names in required.items()}
    result = derive(source)
    for layer, outputs in result.items():
        for name in outputs:
            if name not in source[layer]:
                require(not (base / layer / name).exists(), f"existing target {layer}/{name}")
    destination.mkdir(parents=True)
    report = {}
    for layer, outputs in result.items():
        for name, data in sorted(outputs.items()):
            path = destination / layer / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as handle:
                handle.write(data)
            require(path.read_bytes() == data, f"write failed {name}")
            old = source[layer].get(name)
            report[layer + "/" + name] = {"original": digest(old) if old is not None else None, "new": digest(data)}
    (destination / "manifest.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--inputs", type=Path, help="root containing server, shared and client")
    cli.add_argument("--out", type=Path, help="new output directory outside the inputs")
    cli.add_argument("--list-inputs", action="store_true", help="list required paths and exit")
    args = cli.parse_args()
    if args.list_inputs:
        for layer, names in inputs().items():
            for name in names:
                print(layer + "/" + name)
        return
    if not args.inputs or not args.out:
        cli.error("--inputs and --out are required for a build")
    try:
        result = build(args.inputs, args.out)
    except (OSError, ValueError, KeyError, IndexError) as exc:
        sys.exit(f"Build failed. Check your inputs. {exc}")
    print("Built " + ", ".join(f"{len(paths)} {layer}" for layer, paths in result.items()))
    print("Review manifest.json and follow the Java, native and database steps before use.")


if __name__ == "__main__":
    main()

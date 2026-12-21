"""Offline checks. Set CREST_INPUTS for a dry build using your own extracted files."""
import binascii
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from struct import pack, unpack

import build as b
from formats import Table, chunk, leaves, registry, strings, template
from native import port


def iff(kind, fields):
    inner = b"".join(chunk(k, v) for k, v in fields)
    return chunk(b"FORM", kind + chunk(b"FORM", b"0000" + inner))


def game_id(name):
    # The game uses the non-reflected variant of CRC-32 for template identifiers.
    reverse = lambda n, size: int(f"{n:0{size}b}"[::-1], 2)
    value = binascii.crc32(bytes(reverse(x, 8) for x in name.encode("ascii")))
    return unpack("<i", pack("<I", reverse(value, 32)))[0]


class Port(unittest.TestCase):
    def test_registration_ids(self):
        sql = (b.ROOT / "database/register.sql").read_text(encoding="utf-8")
        rows = [(int(k), name) for k, name in re.findall(r"register_template\((-?\d+), '([^']+)'\);", sql)]
        self.assertEqual(rows, b.registrations())
        self.assertEqual(len(set(rows)), 6)
        for key, name in rows:
            self.assertEqual(game_id(name), key)

    def test_registry(self):
        data = iff(b"CSTB", [(b"DATA", pack("<I", 1)), (b"CRCT", pack("<I", 1)),
                             (b"STRT", bytes(4)), (b"STNG", b"local\0")])
        for repack in (False, True):
            out = registry(data, b.registrations(), repack=repack)
            parts = leaves(out, [b"CRCT", b"STRT", b"STNG"])
            keys, offsets = [unpack("<7I", parts[tag]) for tag in (b"CRCT", b"STRT")]
            self.assertEqual(sorted(keys), list(keys))
            names = [parts[b"STNG"][i:].split(b"\0", 1)[0].decode() for i in offsets]
            self.assertEqual(dict(zip(keys, names)), {1: "local", **{k & 0xffffffff: v for k, v in b.registrations()}})
            for entry in [(1, "elsewhere"), (2, "local")]:
                with self.assertRaises(ValueError):
                    registry(out, [entry])

    def test_table(self):
        row = b"mine\0" + pack("<fi", 1.5, -1)
        data = iff(b"DTII", [(b"COLS", pack("<I", 3) + b"name\0mass\0flag\0"),
                             (b"TYPE", b"s\0f\0i\0"), (b"ROWS", pack("<I", 1) + row)])
        out = b.extend(data, {"name": "mine"}, {"name": "new", "mass": 3.25})
        tab = Table(out)
        self.assertTrue(tab.raw[4:].startswith(row))
        self.assertEqual(tab.select(name="new"), {"name": "new", "mass": 3.25, "flag": -1})
        with self.assertRaises(ValueError):
            b.extend(out, {"name": "mine"}, {"name": "new"})
        with self.assertRaises(ValueError):
            b.extend(data, {"name": "missing"}, {"name": "other"})

    def test_strings(self):
        data = pack("<IBII", 0xabcd, 1, 1, 0)
        once = strings(data, {"first": "A \U0001f680"})
        twice = strings(once, {"new": "Second"})
        self.assertIn("A \U0001f680".encode("utf-16le"), twice)
        self.assertEqual(unpack("<II", twice[5:13]), (3, 2))
        with self.assertRaises(ValueError):
            strings(twice, {"new": "Another"})

    def test_template_fields(self):
        data = iff(b"TEST", [(b"XXXX", b"field\0\x01old\0"), (b"KEEP", b"opaque")])
        out = template(data, {"field": b"\x01new\0"})
        self.assertIn(b"field\0\x01new\0", out)
        self.assertIn(b"opaque", out)
        with self.assertRaises(ValueError):
            template(data, {"other": b"\x01new\0"})

    def test_assets_and_patches(self):
        resources = b.art()
        self.assertEqual(len(resources), 24)
        self.assertIn(b"bridge\0", resources[b.PORTAL])
        self.assertIn(b.FLOOR, resources)
        self.assertIn(b.EFFECTS, resources)
        for component in port.FILES:
            self.assertEqual([path for path, _ in port.read_patch(component)], list(port.FILES[component]))
        self.assertEqual(sum(map(len, b.inputs().values())), 25)

    @unittest.skipUnless(os.getenv("CREST_INPUTS"), "set CREST_INPUTS to your local input root")
    def test_real_data(self):
        base = Path(os.environ["CREST_INPUTS"])
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out"
            result = b.build(base, out)
            self.assertEqual({key: len(paths) for key, paths in result.items()},
                             {"server": 9, "shared": 8, "client": 34})
            self.assertEqual(len(json.loads((out / "manifest.json").read_bytes())), 51)
            for name in (b.PORTAL, b.FLOOR, b.MOUNTS):
                self.assertEqual(result["client"][name], result["shared"][name])
            self.assertIn(b"old_flurry.razor_crest_deed\0", result["server"][b.DEED])
            self.assertIn(b.EFFECTS.encode(), result["client"][b.shared(b.SHIP)])
            self.assertEqual(len(Table(result["server"][b.INTERIOR]).rows), 2)
            for key in b.TABLES:
                path = "datatables/" + key + ".iff"
                old, new = Table((base / "server" / path).read_bytes()), Table(result["server"][path])
                self.assertEqual(len(new.rows), len(old.rows) + 1)
                self.assertTrue(new.raw[4:].startswith(old.raw[4:]))
            with self.assertRaises(ValueError):
                b.build(base, out)


if __name__ == "__main__":
    unittest.main()

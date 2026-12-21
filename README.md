# Razor Crest · Old Flurry

A single-pilot **player-on-board ship** and redeemable deed for compatible SWG Source servers. Fly from the pilot chair, leave the controls, walk down the ramp to the aft terminal and return to the chair. The pilot can stay in a group without bringing passengers.

**Strictly noncommercial fan art.** You may share, trade and modify Old Flurry’s contributions for free with credit. No real-world money may be earned from this work or its modifications. Read the [license](LICENSE) before using or sharing it. This unofficial project is unaffiliated with the game’s creators and rights holders.

| Feature | Reference setup |
| --- | --- |
| Pilot | One. Uses the existing YT-2400 certification, granted to Rebel, Imperial and neutral Master Pilots on the reference server |
| Hull | 10,000 HP, 5,255,250 component mass, 0.82 maximum speed modifier |
| Systems | Flight computer, YT-2400 fitting compatibility, two pilot cannon mounts and twin engine and booster effects |
| Interior | One lit bridge cell with an open ramp, working pilot chair, aft terminal and canopy camera collision |
| Delivery | Finished deed. The pilot fits components before launch. Each server chooses its own free distribution method. |

## What you need

This is an integration kit for operators with a working SWG Source build, a compatible client and the original YT-2400 data. It requires local game files, a Java script build, C++ server and client builds and access to your template registry. It does not include a standalone game, a full game data tree or ready-to-run executables.

- [Art](art/README.md) contains 24 compiled ship assets and their [dependency list](art/resources.json).
- [Build instructions](INSTALL.md) cover data generation, template registration, packing, launch checks and recovery.
- [Java](java/README.md) contains the deed and changes for POB recognition, solo boarding, owner arrival and pilot exit.
- [Native](native/README.md) covers the seat transfer, launch interface and an optional bridge compatibility fix.
- [Database](database/register.sql) registers the six ship, control device and deed template names. A [read-only check](database/verify.sql) is included.

## Start here

Use Python 3.10 or newer. The Python tools use the standard library. Run from the repository root.

```sh
python -m unittest -v
python build.py --list-inputs
```

The first command checks the package. The second prints the 25 paths to extract from your own game data. Follow [INSTALL.md](INSTALL.md) before deploying. A complete build generates 9 server, 8 shared and 34 client resources in a separate directory. The repository never connects to your server or changes your database automatically.

## Test status

The generated files matched the reference ship integration byte for byte on its original inputs. The Java edits compiled against the matching source, and local fixtures exercised deed redemption, solo boarding, seat transfer and client launch behavior. The reference pilot left the seat, returned to it and flew again. Every fork still needs its own compile, clean-client test, guest rejection test and in-game flight. A different source revision may require a manual merge.

The original game, trademarks and third-party material remain the property of their respective owners. Supply your own compatible game data and obtain any permissions required for your use.

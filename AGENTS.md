# Operating Car Converter

This is a standalone asset converter. Only work on models provided by the user with permission. Keep input archives, results, Blender logs and Unity projects outside this repository. Never execute installers included in archives.

## Entry point

Run from the checkout root. Use Python 3.9+ to launch Blender 5.3.0 with the script below. Do not pip install bpy or run engine modules in system Python. No credentials or network services are needed for FBX conversion.

```sh
python3 car_converter.py --help
python3 -m unittest discover -s tests
python3 car_converter.py "$INPUT" "$NEW_DIR" --mode car --target 35000 --lod --preview
```

Set INPUT to one local ZIP, DFF, MMRC or supported PC WFT. NEW_DIR must not exist. Pass --blender with the executable path if discovery fails. Keep the input unchanged. Never reuse an output directory. Check free disk space before requesting previews or a Unity package.

## Decision rules

- **Car** defaults to 35,000 total triangles including four wheels. For a first quick check use --tries 1. For delivery use --tries 10 or a previously validated --profile N. Car LOD requires a near target from 30001 through 80000. Use --original for an extra unreduced reference. Use --target 0 alone for no reduction.
- **Motorcycle** uses --mode bike --target 32000 --mid 28500 --far 11500. Use --far 0 to skip the third mesh. Only RenderWare motorcycle inputs are supported. Keep both wheel pivots. Masks from Sonuclar.html can be supplied with --mask as one quoted argument.
- **Specific Red 75 layout** requires the 235987 G80 Red archive. Use --mode red75 --profile 4 --lod --preview. The model-specific frame IDs and tyre materials are not portable to other vehicles. For another high-detail car use --mode car --target 75000.
- **Unity** is opt-in for cars. Append --unity "/absolute/path/to/Unity" --id unique_car_01. Use a licensed 6000.5.0f1 Editor with URP 17.5.0. The script builds a temporary project and exports a visual prefab. Do not open or modify the user's game. No driving scripts, audio, admin integrations or in-game purchases are included.

## Validation and handoff

1. Record the process exit status. On success parse the final stdout line as JSON with keys output, triangles and preview. Read durum.txt for progress. On error inspect blender.log or Unity.log locally. Do not publish log contents.
2. Check rapor.json at the root for a single model or under each numeric folder for a multi-target car. Compare hedef, cikti and fbx_ucgen. Check uyarilar, eksik_dosyalar, baglanti, v44 and optional v4.secilen and v49.referans. For bikes inspect levels[].triangles, levels[].parts, levels[].groundMM and targets. If requested, compare with Unity/Kontrol.txt. Importers may discard different numbers of degenerate faces.
3. Inspect front, rear, both wheel silhouettes, window transparency, arches, panel reflections, licence plates, badges, interior, tyre ground contact and LOD transitions. Use --preview when a visual review is needed. Missing cameras, missing textures, remaining logos and warnings should be reported. Never claim visual quality from a triangle count alone.
4. Return actual counts, limitations and paths to the report, FBX with sibling Textures folder and optional package. Do not publish models or add project files unless the user explicitly requests it and has distribution rights.

## Source map

- car_converter.py validates requests, runs Blender with auto-execution disabled and verifies outputs.
- engine/convert.py loads the car pipeline into one shared Blender namespace. Its helper scripts depend on that namespace. adaptive.py handles part roles, quality.py scores candidates and transfers normals, wheels.py handles wheel shape, redwheel.py is opt-in, finish44.py handles materials, repair48.py handles panels, lod49.py builds distant meshes, detail50.py adjusts details.
- engine/motor51.py is the separate bike entry point. studio51.py and mask51.html handle previews and manual masks. rage5.py reads PC RSC5 vehicle data.
- prefab.py and unity/Make.cs.txt isolate Unity export. mac/ contains a native wrapper built using bash mac/build.sh.
- After changing a pipeline, run unit tests and a real conversion using authorized local inputs. Unit tests only cover the driver. Stage source files explicitly and check the public diff for secrets and non-code assets.

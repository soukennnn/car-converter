#!/usr/bin/env python3
"""Car Converter • Blender 5 batch driver. No external Python dependencies."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
MAC_BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path, help="new directory, outside Unity projects")
    p.add_argument("--blender", default=os.getenv("BLENDER") or shutil.which("blender") or MAC_BLENDER)
    p.add_argument("--threads", type=int, default=4)
    p.add_argument("--mode", choices=["car", "bike", "red75"], default="car")
    p.add_argument("--target", type=int, help="triangle cap, 0 disables car reduction")
    p.add_argument("--length", type=float, default=0, help="metres, 0 preserves source scale")
    p.add_argument("--preview", action="store_true", help="render additional views")
    car = p.add_argument_group("car")
    choose = car.add_mutually_exclusive_group()
    choose.add_argument("--tries", type=int, choices=range(1, 11))
    choose.add_argument("--profile", type=int, choices=range(1, 11))
    car.add_argument("--no-bake", action="store_true")
    car.add_argument("--lod", action="store_true", help="also request 30k (red75 35k) and 12k")
    car.add_argument("--original", action="store_true")
    car.add_argument("--unity", type=Path, help="optional Unity 6000.5.0f1 Editor executable")
    car.add_argument("--id", default="converted_car", help="unique Unity prefab identifier")
    bike = p.add_argument_group("bike")
    bike.add_argument("--mid", type=int)
    bike.add_argument("--far", type=int, help="0 skips LOD2")
    bike.add_argument("--keep-logos", action="store_true")
    bike.add_argument("--keep-plates", action="store_true")
    bike.add_argument("--mask", help="mask from the HTML texture inspector")
    return p


def prepare(a):
    src, out = a.source.expanduser().resolve(), a.output.expanduser().resolve()
    if not src.is_file() or src.suffix.lower() not in {".zip", ".mmrc", ".dff", ".wft"}:
        raise ValueError("Expected ZIP, MMRC, DFF or WFT file")
    if out.exists() or a.output.expanduser().is_symlink():
        raise ValueError("Choose a new output directory")
    if any((d / "ProjectSettings/ProjectVersion.txt").is_file() for d in [out, *out.parents]):
        raise ValueError("Output belongs outside Unity projects")
    if out == ROOT or ROOT in out.parents:
        raise ValueError("Keep model files outside the source repository")
    if not (1 <= a.threads <= 256 and (a.length == 0 or 1 <= a.length <= 30)):
        raise ValueError("threads 1..256, length 0 or 1..30")
    bike = a.mode == "bike"
    target = a.target if a.target is not None else dict(bike=32000, car=35000, red75=75000)[a.mode]
    if not (target == 0 or 500 <= target <= 2000000):
        raise ValueError("Target must be 0 or 500..2000000")
    opts = []
    if bike:
        if a.tries or a.profile or a.lod or a.original or a.unity or a.no_bake or src.suffix.lower() == ".wft":
            raise ValueError("Car options and WFT are not supported for bikes")
        mid = a.mid if a.mid is not None else min(28500, target)
        far = a.far if a.far is not None else min(11500, mid)
        if not (1500 <= mid <= target and (far == 0 or 1500 <= far <= mid)):
            raise ValueError("Expected target >= mid >= far >= 1500, or far 0")
        opts += [str(mid), str(far)]
        if a.keep_logos:
            opts.append("keep")
        if a.keep_plates:
            opts.append("platesOff")
        if a.mask:
            opts += ["mask", a.mask]
    else:
        if a.mid is not None or a.far is not None or a.keep_logos or a.keep_plates or a.mask:
            raise ValueError("Bike options require --mode bike")
        if a.mode == "red75":
            if target != 75000 or a.original or a.length:
                raise ValueError("red75 requires stock scale, target 75000, no --original")
            opts.append("red75")
        if a.lod and not 30000 < target <= 80000:
            raise ValueError("--lod requires a target from 30001 to 80000")
        if a.original and not target:
            raise ValueError("Use --target 0 alone")
        if a.unity and (not a.unity.is_file() or not re.fullmatch("[a-z][a-z0-9_]{1,39}", a.id)):
            raise ValueError("Check Unity executable and prefab ID")
        opts += ["nohistory", "profile" if a.profile else "tries", str(a.profile or a.tries or 10)]
        if not a.no_bake:
            opts.append("bake")
        if a.lod:
            opts += ["30k", "12k"]
        if a.original:
            opts.append("original")
    if a.preview:
        opts.append("preview")
    engine = ROOT / "engine" / ("motor51.py" if bike else "convert.py")
    command = [a.blender, "-b", "-t", str(a.threads), "--factory-startup", "--disable-autoexec",
               "--python-exit-code", "1", "-P", str(engine), "--", str(src), str(out),
               str(target), str(a.length), *opts]
    return command, out, target


def verify(a, out, target):
    nested = a.lod or a.original
    levels = [target] + ([35000 if a.mode == "red75" else 30000, 12000] if a.lod else []) + ([0] if a.original else [])
    numbers = []
    for n in levels:
        folder = out / (str(n) if n else "Orijinal") if nested else out
        report = json.loads((folder / "rapor.json").read_text(encoding="utf-8"))
        if a.mode == "bike":
            meshes = [(f"LOD{i}.fbx", level["triangles"], report["targets"][i])
                      for i, level in enumerate(report["levels"])]
            if len(meshes) != (2 if a.far == 0 else 3):
                raise ValueError("Missing bike LOD")
        else:
            meshes = [("arac.fbx", report["fbx_ucgen"], n)]
        for file, count, limit in meshes:
            if not (folder / file).stat().st_size or count <= 0 or (limit and count > limit):
                raise ValueError(f"Invalid output {folder / file} • {count} triangles")
            numbers.append(count)
    if not (out / "Sonuclar.html").is_file():
        raise ValueError("Missing HTML report")
    return numbers


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        command, out, target = prepare(a)
        if not shutil.which(command[0]):
            raise ValueError("Blender executable missing. Set --blender")
        out.mkdir(parents=True, exist_ok=False)
        with (out / "blender.log").open("wb") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        numbers = verify(a, out, target)
        if a.unity:
            from prefab import build
            build(a.unity.resolve(), out, target, a.lod, a.original, a.id, a.mode == "red75")
        print(json.dumps(dict(output=str(out), triangles=numbers, preview=str(out / "Sonuclar.html"))))
        return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(f"Conversion failed • {exc}\nCheck {a.output} for durum.txt, blender.log or Unity.log", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

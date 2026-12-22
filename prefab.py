"""Build a URP model prefab in a temporary, isolated Unity project."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def build(editor, out, target, lod, original, ident, red75=False):
    template = Path(__file__).resolve().parent / "unity" / "Make.cs.txt"
    if shutil.disk_usage(tempfile.gettempdir()).free < 4_000_000_000:
        raise OSError("Need 4 GB of temporary space for Unity")
    source = out / str(target) if lod or original else out
    package = out / "Unity"
    package.mkdir()
    with tempfile.TemporaryDirectory(prefix="CarConverter-") as tmp:
        project = Path(tmp).resolve()
        for folder in ["Assets/Input", "Assets/Editor", "Packages", "ProjectSettings"]:
            (project / folder).mkdir(parents=True)
        deps = {"com.unity.modules." + name: "1.0.0"
                for name in ("audio", "physics", "jsonserialize", "imageconversion")}
        deps["com.unity.render-pipelines.universal"] = "17.5.0"
        (project / "Packages/manifest.json").write_text(json.dumps({"dependencies": deps}))
        (project / "ProjectSettings/ProjectVersion.txt").write_text("m_EditorVersion: 6000.5.0f1\n")
        for folder in [source] + ([out / ("35000" if red75 else "30000"), out / "12000"] if lod else []):
            dest = project / "Assets/Input"
            if folder != source:
                dest /= folder.name
                dest.mkdir()
                ref = json.loads((folder / "rapor.json").read_text(encoding="utf-8"))
                near = json.loads((source / "rapor.json").read_text(encoding="utf-8"))
                if ref.get("v49", {}).get("referans") == near["fbx_ucgen"]:
                    (dest / "ortak49.txt").write_text("shared")
            shutil.copyfile(folder / "arac.fbx", dest / "arac.fbx")
            (dest / "Textures").mkdir()
            for tex in (folder / "Textures").glob("*.png"):
                if not tex.is_symlink() and tex.is_file():
                    shutil.copyfile(tex, dest / "Textures" / tex.name)
        code = template.read_text(encoding="utf-8").replace("VEHICLEID", ident)
        if red75:
            code = code.replace("30000", "35000")
        (project / "Assets/Editor/Make.cs").write_text(code, encoding="utf-8")
        subprocess.run([str(editor), "-batchmode", "-quit", "-nographics", "-job-worker-count", "3",
                        "-projectPath", str(project), "-executeMethod", "Make.Run",
                        "-logFile", str(out / "Unity.log")], check=True, cwd=project,
                       timeout=900, env=dict(os.environ, HC_OUT=str(package)))
        if not (package / "Kontrol.txt").is_file() or not (package / (ident+"-Model.unitypackage")).stat().st_size:
            raise OSError("Incomplete Unity export")

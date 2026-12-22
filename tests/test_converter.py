import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import car_converter as converter


class DriverTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        self.src = self.base / "vehicle with spaces.zip"
        self.src.write_bytes(b"placeholder")
        self.out = self.base / "result"

    def args(self, *extra):
        return converter.parser().parse_args([str(self.src), str(self.out), *extra])

    def reject(self, *options):
        with self.assertRaises(ValueError):
            converter.prepare(self.args(*options))

    def test_car(self):
        cmd, _, cap = converter.prepare(self.args("--lod"))
        self.assertEqual(cap, 35000)
        for flag in ("--disable-autoexec", "--factory-startup", "30k", "12k", "bake", "nohistory", str(self.src)):
            self.assertIn(flag, cmd)

    def test_red(self):
        cmd, _, cap = converter.prepare(self.args("--mode", "red75", "--profile", "4", "--lod"))
        self.assertEqual(cap, 75000)
        self.assertIn("red75", cmd)
        self.assertNotIn("tries", cmd)
        self.reject("--mode", "red75", "--target", "35000")

    def test_bike(self):
        cmd, _, cap = converter.prepare(self.args("--mode", "bike", "--far", "0", "--keep-logos"))
        self.assertEqual(cap, 32000)
        self.assertEqual(cmd[-3:], ["28500", "0", "keep"])
        self.reject("--mode", "bike", "--mid", "11000", "--far", "15000")
        self.reject("--mode", "bike", "--lod")
        self.reject("--mid", "30000")

    def test_unsafe_inputs(self):
        for option, value in (("--length", "nan"), ("--length", "31"), ("--threads", "0"), ("--target", "-1")):
            self.reject(option, value)
        self.reject("--target", "12000", "--lod")
        self.reject("--unity", str(self.src), "--id", "../a")
        self.src = self.src.with_suffix(".exe")
        self.src.touch()
        self.reject()

    def test_existing_output(self):
        self.out.mkdir()
        self.reject()

    def test_unity_tree(self):
        settings = self.base / "ProjectSettings"
        settings.mkdir()
        (settings / "ProjectVersion.txt").touch()
        self.out = self.base / "Assets" / "Models" / "temp"
        self.reject()

    def test_result_contract(self):
        self.out.mkdir()
        (self.out / "Sonuclar.html").touch()
        (self.out / "arac.fbx").write_bytes(b"test")
        (self.out / "rapor.json").write_text(json.dumps({"fbx_ucgen": 34999}))
        self.assertEqual(converter.verify(self.args(), self.out, 35000), [34999])
        with self.assertRaises(ValueError):
            converter.verify(self.args(), self.out, 12000)

    def test_single_process(self):
        def simulate(args, **kwargs):
            self.assertFalse(kwargs.get("shell", False))
            self.assertTrue(kwargs["check"])
            (self.out / "arac.fbx").write_bytes(b"test")
            (self.out / "rapor.json").write_text('{"fbx_ucgen": 30000}')
            (self.out / "Sonuclar.html").touch()
        with patch("car_converter.subprocess.run", side_effect=simulate) as run:
            self.assertEqual(converter.main([str(self.src), str(self.out), "--blender", "python3"]), 0)
            run.assert_called_once()


if __name__ == "__main__":
    unittest.main()

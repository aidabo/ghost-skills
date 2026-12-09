"""Checks for the scripts (no API call, no ffmpeg run). Run: python3 skills/event-photo-video/tests/test_scripts.py"""
import importlib.util
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

SCRIPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts")
sys.path.insert(0, SCRIPTS)


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script), *args], capture_output=True, text=True)


class DsTests(unittest.TestCase):
    def _main(self, argv):
        ds = load("ds")
        seen = {}

        class FakeClient:
            def __init__(self, base, env_files):
                seen["base"] = base

        with mock.patch.object(ds, "Client", FakeClient), \
                mock.patch.dict(ds.__dict__, {}), \
                mock.patch.object(sys, "argv", ["ds.py"] + argv), \
                mock.patch.object(ds, "cmd_edit", lambda a, c: None):
            ds.main()
        return seen

    def test_edit_keeps_api_base_url(self):
        seen = self._main(["edit", "--prompt", "p.txt", "--base", "masked.jpg", "--out", "o.png"])
        self.assertTrue(seen["base"].startswith("https://"), seen["base"])

    def test_api_base_must_be_dashscope(self):
        r = run("ds.py", "--api-base", "https://evil.example/api/v1", "--dry-run",
                "edit", "--prompt", "p.txt", "--base", "masked.jpg", "--out", "o.png")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("DashScope", r.stderr + r.stdout)


class RefsTests(unittest.TestCase):
    def test_keep_is_required(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            photo = os.path.join(d, "p.jpg")
            Image.new("RGB", (40, 40)).save(photo)
            r = run("refs.py", "--photo", photo, "--out-dir", os.path.join(d, "out"))
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse(os.path.exists(os.path.join(d, "out", "ref_people.jpg")))


class RegcompTests(unittest.TestCase):
    def test_creates_out_dir(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as d:
            img = Image.new("RGB", (400, 300))
            img.putdata([((x * 7) % 256, (y * 5) % 256, ((x + y) * 3) % 256) for y in range(300) for x in range(400)])
            base, gen, mask = (os.path.join(d, n) for n in ("b.png", "g.png", "m.png"))
            img.save(base); img.save(gen)
            Image.new("L", (400, 300), 255).save(mask)
            out = os.path.join(d, "stills", "x.png")
            r = run("regcomp.py", "--base", base, "--gen", gen, "--mask", mask, "--out", out)
            self.assertEqual(r.returncode, 0, r.stderr[-500:])
            self.assertTrue(os.path.exists(out))


class AssembleTests(unittest.TestCase):
    def test_ffmpeg_failure_keeps_previous_output(self):
        asm = load("assemble")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "final.mp4")
            with open(out, "w") as fh:
                fh.write("previous")
            argv = ["assemble.py", "--size", "1920x1080", "--out", out, "--scene", "a.png:5", "--bgm", "b.mp3"]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(asm, "parse_scene", lambda s: {"path": "a.png", "dur": 5.0}), \
                    mock.patch.object(asm, "scene_filter", lambda i, s, w, h, fps: f"[{i}:v]null[s{i}]"), \
                    mock.patch.object(asm, "probe_duration", lambda p: 60.0), \
                    mock.patch.object(asm, "measure_loudness", lambda *x: {k: "0" for k in ("input_i", "input_tp", "input_lra", "input_thresh", "target_offset")}), \
                    mock.patch.object(asm.subprocess, "run", side_effect=subprocess.CalledProcessError(1, "ffmpeg")):
                with self.assertRaises(BaseException):
                    asm.main()
            with open(out) as fh:
                self.assertEqual(fh.read(), "previous")

    def test_backup_names_do_not_collide(self):
        asm = load("assemble")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "final.mp4")
            for text in ("one", "two"):
                with open(out, "w") as fh:
                    fh.write(text)
                asm.backup_existing(out)
            self.assertEqual(len(os.listdir(os.path.join(d, "backup"))), 2)


if __name__ == "__main__":
    unittest.main(verbosity=1)

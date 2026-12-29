import contextlib
import io
import os
import tempfile
import unittest

import validate_registry


class RefusesLinks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = os.path.join(tmp.name, "registry")
        self.outside = os.path.join(tmp.name, "outside")
        os.makedirs(self.outside)
        with open(os.path.join(self.outside, "key"), "w") as f:
            f.write("not a real key\n")
        self.skill = os.path.join(self.root, "skills", "ops", "sample")
        os.makedirs(self.skill)
        with open(os.path.join(self.skill, "SKILL.md"), "w") as f:
            f.write("---\nname: sample\ndescription: d\nversion: 1\nauthor: a\n"
                    "license: MIT\ncategory: ops\ndatawatch_min_version: 1\n---\n")
        saved = validate_registry.ROOT
        self.addCleanup(setattr, validate_registry, "ROOT", saved)
        validate_registry.ROOT = self.root
        validate_registry.errors.clear()

    def run_check(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            try:
                validate_registry.main()
            except SystemExit as e:
                return e.code, out.getvalue()
        return 0, out.getvalue()

    def assert_refused(self, path):
        code, out = self.run_check()
        self.assertEqual(code, 1, out)
        self.assertIn(f"{path}: symlinks are not allowed", out)

    # Source: operator 2026-12-26 16:38, the community check refuses links leaving a skill or plugin.
    def test_no_link_passes(self):
        self.assertEqual(self.run_check()[0], 0)

    # Source: operator 2026-12-26 16:38, the community check refuses links leaving a skill or plugin.
    def test_file_link_out_of_a_skill(self):
        os.symlink(os.path.join(self.outside, "key"), os.path.join(self.skill, "notes.md"))
        self.assert_refused("skills/ops/sample/notes.md")

    # Source: operator 2026-12-26 16:38, the community check refuses links leaving a skill or plugin.
    def test_folder_link_out_of_a_skill(self):
        os.symlink(self.outside, os.path.join(self.skill, "data"))
        self.assert_refused("skills/ops/sample/data")

    # Source: operator 2026-12-26 16:38, the community check refuses links leaving a skill or plugin.
    def test_dangling_link_in_a_plugin_folder(self):
        os.makedirs(os.path.join(self.root, "plugins", "ops"))
        os.symlink("../../../gone", os.path.join(self.root, "plugins", "ops", "README.md"))
        self.assert_refused("plugins/ops/README.md")

    # Source: operator 2026-12-26 16:38, the community check refuses links leaving a skill or plugin.
    def test_plugins_folder_itself_a_link(self):
        os.symlink(self.outside, os.path.join(self.root, "plugins"))
        self.assert_refused("plugins")


if __name__ == "__main__":
    unittest.main()

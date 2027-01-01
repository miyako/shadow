import contextlib
import io
import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import bump_version, package_component


ROOT = Path(__file__).resolve().parents[1]


class MigrationContractTests(unittest.TestCase):
    def test_mode_bump_uses_stable_numeric_versions(self):
        self.assertEqual(bump_version.next_version("21.0.0", "patch"), "21.0.1")
        self.assertEqual(bump_version.next_version("21.0.0", "minor"), "21.1.0")
        self.assertEqual(bump_version.next_version("21.0.0", "major"), "22.0.0")
        version = bump_version.read_plist_version(ROOT)
        self.assertEqual(version, bump_version.validate_version(version))

    def test_package_contains_contents_layout_and_plist(self):
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "shadow.zip"
            with contextlib.redirect_stdout(io.StringIO()):
                package_component.package(str(output), include_binary=False)
            with zipfile.ZipFile(output) as archive:
                names = set(archive.namelist())
                self.assertIn("shadow.4dbase/", names)
                self.assertIn("shadow.4dbase/Contents/", names)
                self.assertIn("shadow.4dbase/Contents/Info.plist", names)
                self.assertIn("shadow.4dbase/Contents/Project/shadow.4DProject", names)
                self.assertNotIn("shadow.4dbase/Project/shadow.4DProject", names)
                info = plistlib.loads(archive.read("shadow.4dbase/Contents/Info.plist"))
                version = bump_version.read_plist_version(ROOT)
                self.assertEqual(info["CFBundleShortVersionString"], version)
                self.assertEqual(info["CFBundleVersion"], version)

    def test_release_is_one_plist_driven_dispatch(self):
        workflow = (ROOT / ".github/workflows/build.yml").read_text(encoding="utf-8")
        self.assertIn("mode:", workflow)
        self.assertIn("default: patch", workflow)
        self.assertNotIn("inputs.tag", workflow)
        self.assertNotIn("inputs.dry-run", workflow)
        self.assertNotIn("inputs.prerelease", workflow)
        self.assertIn("scripts/bump_version.py --mode", workflow)
        self.assertIn("target_commitish: ${{ needs.prepare.outputs.revision }}", workflow)
        self.assertFalse((ROOT / ".github/workflows/bump-version.yml").exists())


if __name__ == "__main__":
    unittest.main()

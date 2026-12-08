"""Exercise release selection and rejection before package recipes are changed."""

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("resolve-release.py")
SPEC = importlib.util.spec_from_file_location("resolve_release", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def release():
    """Create independent metadata for the two binary release architectures."""
    tag = "v2026.12.07.0"
    return {
        "tag_name": tag,
        "draft": False,
        "prerelease": False,
        "assets": [
            {
                "name": f"DSHU-{tag[1:]}-linux-{arch}.deb",
                "browser_download_url": (
                    "https://github.com/Water-Run/deepseek-harness-uncensored/"
                    f"releases/download/{tag}/DSHU-{tag[1:]}-linux-{arch}.deb"
                ),
                "digest": f"sha256:{digit * 64}",
            }
            for arch, digit in (("x64", "a"), ("arm64", "b"))
        ],
    }


class ReleaseTests(unittest.TestCase):
    """Verify checksum requirements and atomic recipe updates."""

    def test_selects_the_requested_architecture(self):
        self.assertEqual(MODULE.resolve(release(), "x86_64")["sha256"], "a" * 64)
        self.assertEqual(MODULE.resolve(release(), "aarch64")["sha256"], "b" * 64)

    def test_rejects_missing_or_untrusted_release_assets(self):
        for change in ("digest", "url", "missing", "duplicate", "draft", "prerelease", "tag"):
            with self.subTest(change=change):
                data = release()
                if change == "digest":
                    data["assets"][0]["digest"] = ""
                elif change == "url":
                    data["assets"][0]["browser_download_url"] = "https://example.com/file.deb"
                elif change == "missing":
                    data["assets"].pop(0)
                elif change == "duplicate":
                    data["assets"].append(data["assets"][0].copy())
                elif change == "tag":
                    data["tag_name"] = "v2026.12.07.0\nbuild=true"
                else:
                    data[change] = True
                with self.assertRaises(ValueError):
                    MODULE.resolve(data, "x86_64")

    def test_recipe_is_unchanged_if_second_architecture_is_invalid(self):
        data = release()
        data["assets"][1]["digest"] = ""
        with tempfile.TemporaryDirectory(prefix="dshu-release-test-") as root:
            source = Path(root, "release.json")
            recipe = Path(root, "PKGBUILD")
            source.write_text(json.dumps(data))
            original = SCRIPT.with_name("PKGBUILD").read_text()
            recipe.write_text(original)
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(source), "--pkgbuild", str(recipe)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Missing SHA-256 digest", result.stderr)
            self.assertEqual(recipe.read_text(), original)

    def test_cli_updates_both_checksums_and_outputs(self):
        with tempfile.TemporaryDirectory(prefix="dshu-release-test-") as root:
            source = Path(root, "release.json")
            recipe = Path(root, "PKGBUILD")
            output = Path(root, "output")
            source.write_text(json.dumps(release()))
            recipe.write_text(SCRIPT.with_name("PKGBUILD").read_text())
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(source), "--arch", "aarch64",
                 "--pkgbuild", str(recipe), "--github-output", str(output)],
                capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(f"sha256sums_x86_64=('{64 * 'a'}')", recipe.read_text())
            self.assertIn(f"sha256sums_aarch64=('{64 * 'b'}')", recipe.read_text())
            self.assertIn("asset=DSHU-2026.12.07.0-linux-arm64.deb\n", output.read_text())


if __name__ == "__main__":
    unittest.main()

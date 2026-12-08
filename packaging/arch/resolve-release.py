#!/usr/bin/env python3
"""Pin an upstream GitHub release and its SHA-256 digests in the PKGBUILD."""

import argparse
import json
import re
from pathlib import Path


def resolve(release: dict, architecture: str) -> dict[str, str]:
    """Return verified release metadata for one supported Arch architecture."""
    tag = release.get("tag_name", "")
    if not re.fullmatch(r"v\d{4}\.\d{2}\.\d{2}\.\d+", tag):
        raise ValueError(f"Unsupported upstream release tag: {tag!r}")
    if release.get("draft") or release.get("prerelease"):
        raise ValueError("Only published stable releases can be packaged")
    asset_arch = {"x86_64": "x64", "aarch64": "arm64"}[architecture]
    name = f"DSHU-{tag[1:]}-linux-{asset_arch}.deb"
    matches = [asset for asset in release.get("assets", []) if asset.get("name") == name]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one release asset: {name}")
    asset = matches[0]
    url = f"https://github.com/Water-Run/deepseek-harness-uncensored/releases/download/{tag}/{name}"
    if asset.get("browser_download_url") != url:
        raise ValueError("Release asset URL does not match the upstream repository")
    digest = asset.get("digest", "")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", digest):
        raise ValueError(f"Missing SHA-256 digest for {name}")
    return {"version": tag[1:], "tag": tag, "asset": name, "sha256": digest[7:]}


def main() -> None:
    """Validate metadata before updating the recipe or writing Actions outputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--arch", choices=("x86_64", "aarch64"), default="x86_64")
    parser.add_argument("--pkgbuild", type=Path)
    parser.add_argument("--github-output", type=Path)
    args = parser.parse_args()
    release = json.loads(args.release.read_text())
    metadata = resolve(release, args.arch)
    if args.pkgbuild:
        recipe = args.pkgbuild.read_text()
        recipe, count = re.subn(r"(?m)^pkgver=.+$", f"pkgver={metadata['version']}", recipe)
        if count != 1:
            raise ValueError("Expected one pkgver in PKGBUILD")
        for arch in ("x86_64", "aarch64"):
            pin = resolve(release, arch)
            recipe, count = re.subn(
                rf"(?m)^sha256sums_{arch}=.+$",
                f"sha256sums_{arch}=('{pin['sha256']}')",
                recipe,
            )
            if count != 1:
                raise ValueError(f"Expected one sha256sums_{arch} in PKGBUILD")
        args.pkgbuild.write_text(recipe)
    if args.github_output:
        with args.github_output.open("a") as output:
            for key, value in metadata.items():
                output.write(f"{key}={value}\n")
    print(json.dumps(metadata))


if __name__ == "__main__":
    main()
